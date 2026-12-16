/**
 * Parsing for analyst-supplied transactions ("Your own data" on the Analyze page).
 *
 * Accepts a JSON object, a JSON array of objects, or CSV with a header row. Columns
 * are matched case-insensitively to the 68 model features; missing features fall
 * back to the training medians so partial records still score. A ground-truth
 * column (is_fraud / label / target) is kept aside for evaluation and is never
 * sent to the model.
 */
import {
  ALLOWED_CATEGORIES,
  CATEGORICAL_COLUMNS,
  FEATURE_MEDIANS,
  FEATURE_NAMES,
  FeatureValue,
} from '../feature-schema';

export const MAX_CUSTOM_ROWS = 100;

/** Defaults for the categorical features (medians only cover numeric ones). */
export const CATEGORICAL_DEFAULTS: Record<string, string> = {
  product_cd: 'W',
  card4: 'visa',
  card6: 'debit',
  purchaser_email_domain: 'gmail.com',
  recipient_email_domain: 'missing',
  device_type: 'desktop',
};

const LABEL_COLUMNS = ['is_fraud', 'isfraud', 'label', 'target', 'fraud'];
const ID_COLUMNS = ['transaction_id', 'transactionid', 'id'];

export interface CustomRow {
  /** 1-based position in the input. */
  index: number;
  /** Identifier column from the input, if any (display only). */
  reference: string | null;
  features: Record<string, FeatureValue>;
  /** 1 = fraud, 0 = authentic, null = unlabelled. */
  label: 0 | 1 | null;
  /** Features that were not supplied and took the default value. */
  defaulted: string[];
}

export interface ParsedCustomData {
  rows: CustomRow[];
  /** Columns that are not model features, ids or labels (ignored). */
  unknownColumns: string[];
  /** Problems that do not stop analysis (e.g. an unseen category). */
  warnings: string[];
  format: 'json' | 'csv';
  truncated: boolean;
}

export class CustomDataError extends Error {}

const FEATURE_LOOKUP = new Map(FEATURE_NAMES.map((name) => [name.toLowerCase(), name]));

export function defaultFeatures(): Record<string, FeatureValue> {
  return { ...FEATURE_MEDIANS, ...CATEGORICAL_DEFAULTS };
}

export function parseCustomData(text: string): ParsedCustomData {
  const trimmed = text.trim();
  if (!trimmed) {
    throw new CustomDataError('Paste or upload some data first.');
  }
  const looksJson = trimmed.startsWith('{') || trimmed.startsWith('[');
  const records = looksJson ? parseJsonRecords(trimmed) : parseCsvRecords(trimmed);
  if (records.length === 0) {
    throw new CustomDataError('No data rows found.');
  }

  const truncated = records.length > MAX_CUSTOM_ROWS;
  const unknown = new Set<string>();
  const warnings = new Set<string>();
  const rows = records.slice(0, MAX_CUSTOM_ROWS).map((record, i) => toRow(record, i + 1, unknown, warnings));

  const matched = rows.some((r) => r.defaulted.length < FEATURE_NAMES.length);
  if (!matched) {
    throw new CustomDataError(
      'None of the columns match the model features (e.g. transaction_amt, card4, product_cd). Download the template to see the expected names.',
    );
  }

  return {
    rows,
    unknownColumns: [...unknown],
    warnings: [...warnings],
    format: looksJson ? 'json' : 'csv',
    truncated,
  };
}

function toRow(record: Record<string, unknown>, index: number, unknown: Set<string>, warnings: Set<string>): CustomRow {
  const features = defaultFeatures();
  const supplied = new Set<string>();
  let label: 0 | 1 | null = null;
  let reference: string | null = null;

  for (const [rawKey, rawValue] of Object.entries(record)) {
    const key = rawKey.trim().toLowerCase();
    if (LABEL_COLUMNS.includes(key)) {
      label = parseLabel(rawValue);
      continue;
    }
    if (ID_COLUMNS.includes(key)) {
      reference = rawValue === null || rawValue === undefined || rawValue === '' ? null : String(rawValue);
      continue;
    }
    const feature = FEATURE_LOOKUP.get(key);
    if (!feature) {
      if (rawKey.trim()) {
        unknown.add(rawKey.trim());
      }
      continue;
    }
    const value = coerce(feature, rawValue, index, warnings);
    if (value !== undefined) {
      features[feature] = value;
      supplied.add(feature);
    }
  }

  // Keep the derived feature consistent with the amount, as the form does.
  if (supplied.has('transaction_amt') && !supplied.has('log_amt')) {
    const amount = Number(features['transaction_amt']);
    if (Number.isFinite(amount) && amount >= 0) {
      features['log_amt'] = Number(Math.log1p(amount).toFixed(4));
      supplied.add('log_amt');
    }
  }

  return {
    index,
    reference,
    features,
    label,
    defaulted: FEATURE_NAMES.filter((name) => !supplied.has(name)),
  };
}

/** Returns undefined for "not supplied" (blank cell) so the default stays. */
function coerce(feature: string, raw: unknown, row: number, warnings: Set<string>): FeatureValue | undefined {
  if (raw === null || raw === undefined) {
    return undefined;
  }
  const text = String(raw).trim();
  if (text === '' || text.toLowerCase() === 'nan' || text.toLowerCase() === 'null') {
    return undefined;
  }

  if (CATEGORICAL_COLUMNS.includes(feature)) {
    const allowed = ALLOWED_CATEGORIES[feature] ?? [];
    const match = allowed.find((opt) => opt.toLowerCase() === text.toLowerCase());
    if (match) {
      return match;
    }
    warnings.add(`Row ${row}: "${text}" is not a known ${feature} value; the model treats it as unseen.`);
    return text.slice(0, 100);
  }

  const num = Number(text);
  if (!Number.isFinite(num)) {
    warnings.add(`Row ${row}: ${feature} = "${text}" is not a number; the default was used.`);
    return undefined;
  }
  return num;
}

function parseLabel(raw: unknown): 0 | 1 | null {
  const text = String(raw ?? '').trim().toLowerCase();
  if (['1', '1.0', 'true', 'fraud', 'yes'].includes(text)) {
    return 1;
  }
  if (['0', '0.0', 'false', 'authentic', 'legit', 'no'].includes(text)) {
    return 0;
  }
  return null;
}

function parseJsonRecords(text: string): Record<string, unknown>[] {
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw new CustomDataError('The JSON could not be parsed. Check for missing quotes or commas.');
  }
  // Accept {"features": {...}} as sent to the API, too.
  if (isPlainObject(parsed) && isPlainObject(parsed['features'])) {
    parsed = parsed['features'];
  }
  const list = Array.isArray(parsed) ? parsed : [parsed];
  if (!list.every(isPlainObject)) {
    throw new CustomDataError('JSON must be an object of feature values or an array of such objects.');
  }
  return list as Record<string, unknown>[];
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** RFC 4180-style CSV: quoted fields, escaped quotes, comma/semicolon/tab delimiters. */
export function parseCsvRecords(text: string): Record<string, unknown>[] {
  const firstLine = text.split(/\r?\n/, 1)[0];
  const delimiter = [',', ';', '\t'].reduce((best, d) => (count(firstLine, d) > count(firstLine, best) ? d : best), ',');
  const table = splitCsv(text, delimiter).filter((row) => row.some((cell) => cell.trim() !== ''));
  if (table.length < 2) {
    throw new CustomDataError('CSV needs a header row and at least one data row.');
  }
  const BOM = String.fromCharCode(0xfeff);
  const header = table[0].map((h) => (h.startsWith(BOM) ? h.slice(1) : h).trim());
  return table.slice(1).map((cells) => Object.fromEntries(header.map((h, i) => [h, cells[i] ?? ''])));
}

function count(line: string, ch: string): number {
  return line.split(ch).length - 1;
}

function splitCsv(text: string, delimiter: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (ch === '"') {
        quoted = false;
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === delimiter) {
      row.push(cell);
      cell = '';
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') {
        i++;
      }
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else {
      cell += ch;
    }
  }
  if (quoted) {
    throw new CustomDataError('CSV has an unclosed quote.');
  }
  row.push(cell);
  rows.push(row);
  return rows;
}

/** Template CSV: every feature column plus an optional is_fraud label. */
export function buildTemplateCsv(samples: { features: Record<string, FeatureValue>; label: 0 | 1 }[]): string {
  const header = ['transaction_id', ...FEATURE_NAMES, 'is_fraud'];
  const escape = (v: FeatureValue | string | number): string => {
    const s = v === null ? '' : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = samples.map((sample, i) =>
    [String(i + 1), ...FEATURE_NAMES.map((n) => escape(sample.features[n] ?? '')), String(sample.label)].join(','),
  );
  return [header.join(','), ...lines].join('\n') + '\n';
}

export interface BatchSummary {
  analysed: number;
  failed: number;
  flagged: number;
  meanProbability: number;
  labelled: number;
  correct: number;
  tp: number;
  fp: number;
  tn: number;
  fn: number;
}

export function summariseBatch(
  results: { label: 0 | 1 | null; prediction?: 'FRAUD' | 'AUTHENTIC'; probability?: number; error?: string }[],
): BatchSummary {
  const s: BatchSummary = { analysed: 0, failed: 0, flagged: 0, meanProbability: 0, labelled: 0, correct: 0, tp: 0, fp: 0, tn: 0, fn: 0 };
  let probSum = 0;
  for (const r of results) {
    if (r.error) {
      s.failed++;
      continue;
    }
    if (!r.prediction) {
      continue; // still pending
    }
    s.analysed++;
    probSum += r.probability ?? 0;
    const predictedFraud = r.prediction === 'FRAUD';
    if (predictedFraud) {
      s.flagged++;
    }
    if (r.label !== null) {
      s.labelled++;
      if (predictedFraud && r.label === 1) s.tp++;
      else if (predictedFraud && r.label === 0) s.fp++;
      else if (!predictedFraud && r.label === 0) s.tn++;
      else s.fn++;
    }
  }
  s.correct = s.tp + s.tn;
  s.meanProbability = s.analysed ? probSum / s.analysed : 0;
  return s;
}
