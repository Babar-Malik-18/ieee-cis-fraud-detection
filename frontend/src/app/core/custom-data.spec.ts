import { AUTHENTIC_SAMPLE, FEATURE_MEDIANS, FEATURE_NAMES, FRAUD_SAMPLE } from '../feature-schema';
import {
  CustomDataError,
  MAX_CUSTOM_ROWS,
  buildTemplateCsv,
  parseCsvRecords,
  parseCustomData,
  summariseBatch,
} from './custom-data';

describe('parseCustomData', () => {
  it('reads a single JSON object, fills missing features and derives log_amt', () => {
    const parsed = parseCustomData('{"Transaction_Amt": 100, "card4": "VISA", "is_fraud": 1}');
    expect(parsed.format).toBe('json');
    expect(parsed.rows).toHaveLength(1);
    const row = parsed.rows[0];
    expect(row.features['transaction_amt']).toBe(100);
    expect(row.features['card4']).toBe('visa');
    expect(row.features['log_amt']).toBeCloseTo(Math.log1p(100), 3);
    expect(row.features['card1']).toBe(FEATURE_MEDIANS['card1']);
    expect(row.features['is_fraud']).toBeUndefined();
    expect(row.label).toBe(1);
    expect(row.defaulted).not.toContain('transaction_amt');
    expect(Object.keys(row.features)).toHaveLength(FEATURE_NAMES.length);
  });

  it('accepts the API request shape {"features": {...}}', () => {
    const parsed = parseCustomData('{"features": {"transaction_amt": 5}}');
    expect(parsed.rows[0].features['transaction_amt']).toBe(5);
  });

  it('reads CSV with quotes, ids, blanks and unknown columns', () => {
    const csv = 'transaction_id,transaction_amt,purchaser_email_domain,notes,label\n' +
      '42,"1,250.5",gmail.com,"said ""hi""",fraud\n' +
      '43,,yahoo.com,,0\n';
    const parsed = parseCustomData(csv);
    expect(parsed.format).toBe('csv');
    expect(parsed.rows.map((r) => r.reference)).toEqual(['42', '43']);
    expect(parsed.unknownColumns).toEqual(['notes']);
    // "1,250.5" is not a plain number -> default kept and a warning raised
    expect(parsed.rows[0].features['transaction_amt']).toBe(FEATURE_MEDIANS['transaction_amt']);
    expect(parsed.warnings.some((w) => w.includes('transaction_amt'))).toBe(true);
    expect(parsed.rows[1].features['purchaser_email_domain']).toBe('yahoo.com');
    expect(parsed.rows.map((r) => r.label)).toEqual([1, 0]);
  });

  it('detects semicolon delimiters and strips a BOM', () => {
    const rows = parseCsvRecords(String.fromCharCode(0xfeff) + 'transaction_amt;card6\r\n10;credit\r\n');
    expect(rows).toEqual([{ transaction_amt: '10', card6: 'credit' }]);
  });

  it('round-trips the downloadable template', () => {
    const csv = buildTemplateCsv([
      { features: AUTHENTIC_SAMPLE, label: 0 },
      { features: FRAUD_SAMPLE, label: 1 },
    ]);
    const parsed = parseCustomData(csv);
    expect(parsed.unknownColumns).toEqual([]);
    expect(parsed.warnings).toEqual([]);
    expect(parsed.rows[1].features).toEqual({ ...FRAUD_SAMPLE });
    expect(parsed.rows.map((r) => r.label)).toEqual([0, 1]);
  });

  it('caps the number of rows and rejects unusable input', () => {
    const many = 'transaction_amt\n' + Array.from({ length: MAX_CUSTOM_ROWS + 5 }, (_, i) => i).join('\n');
    const parsed = parseCustomData(many);
    expect(parsed.rows).toHaveLength(MAX_CUSTOM_ROWS);
    expect(parsed.truncated).toBe(true);

    expect(() => parseCustomData('')).toThrow(CustomDataError);
    expect(() => parseCustomData('{bad json')).toThrow(CustomDataError);
    expect(() => parseCustomData('[1, 2]')).toThrow(CustomDataError);
    expect(() => parseCustomData('foo,bar\n1,2')).toThrow(/None of the columns/);
  });
});

describe('summariseBatch', () => {
  it('computes flags, mean probability and a confusion matrix', () => {
    const s = summariseBatch([
      { label: 1, prediction: 'FRAUD', probability: 0.9 },
      { label: 0, prediction: 'FRAUD', probability: 0.6 },
      { label: 0, prediction: 'AUTHENTIC', probability: 0.1 },
      { label: 1, prediction: 'AUTHENTIC', probability: 0.2 },
      { label: null, prediction: 'AUTHENTIC', probability: 0.2 },
      { label: 1, error: 'boom' },
      { label: 0 }, // still running: neither failed nor analysed
    ]);
    expect(s).toMatchObject({ analysed: 5, failed: 1, flagged: 2, labelled: 4, tp: 1, fp: 1, tn: 1, fn: 1, correct: 2 });
    expect(s.meanProbability).toBeCloseTo(0.4, 5);
  });
});
