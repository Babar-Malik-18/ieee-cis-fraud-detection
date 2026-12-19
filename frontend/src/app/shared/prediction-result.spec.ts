import { TestBed } from '@angular/core/testing';
import { PredictionResponse } from '../feature-schema';
import { PredictionResult, riskBadgeClass } from './prediction-result';

const FRAUD_RESULT: PredictionResponse = {
  prediction: 'FRAUD',
  prediction_code: 1,
  fraud_probability: 0.9462,
  authentic_probability: 0.0538,
  fraud_probability_percent: '94.62%',
  authentic_probability_percent: '5.38%',
  risk_level: 'CRITICAL',
  risk_summary: 'Transaction matches known fraudulent patterns.',
  explanation: [
    { feature: 'card1_historical_fraud_rate', value: 0.6, contribution: 0.31, impact: 'increases_risk', description: 'Card fraud rate' },
  ],
  recommendations: ['Immediate Action: hold transaction.'],
  metadata: { model: 'RF', algorithm: 'RandomForestClassifier', total_features: 68, novelty: 'x', disclaimer: 'Probabilistic.' },
};

describe('PredictionResult', () => {
  it('renders prediction, risk tier, explanation, recommendations and ground truth', async () => {
    const fixture = TestBed.createComponent(PredictionResult);
    fixture.componentRef.setInput('result', FRAUD_RESULT);
    fixture.componentRef.setInput('groundTruth', 'AUTHENTIC');
    await fixture.whenStable();

    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('[data-testid="prediction-label"]')?.textContent).toContain('FRAUD');
    expect(el.querySelector('[data-testid="risk-level"]')?.classList).toContain('badge-critical');
    expect(el.textContent).toContain('94.62%');
    expect(el.textContent).toContain('card1_historical_fraud_rate');
    expect(el.textContent).toContain('Immediate Action: hold transaction.');
    expect(el.querySelector('.ground-truth')?.textContent).toContain('disagrees');
  });

  it('draws the probability gauge and scales contribution bars to the largest factor', async () => {
    const fixture = TestBed.createComponent(PredictionResult);
    fixture.componentRef.setInput('result', {
      ...FRAUD_RESULT,
      explanation: [
        { feature: 'C14', value: 3, contribution: 0.2, impact: 'increases_risk', description: 'Count' },
        { feature: 'D1', value: 0, contribution: -0.1, impact: 'decreases_risk', description: 'Delta' },
      ],
    });
    await fixture.whenStable();

    const el: HTMLElement = fixture.nativeElement;
    const gauge = el.querySelector('[data-testid="probability-gauge"]');
    expect(gauge?.querySelector('figcaption')?.textContent).toContain('94.62% fraud probability');
    expect(gauge?.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true');
    expect(gauge?.querySelector('.gauge-value')?.getAttribute('style')).toContain('stroke-dashoffset: 5.38');
    const bars = Array.from(el.querySelectorAll<HTMLElement>('.contrib-fill')).map((b) => b.style.width);
    expect(bars).toEqual(['100%', '50%']);
  });

  it('maps risk levels to badge classes', () => {
    expect(riskBadgeClass('LOW')).toBe('badge-low');
    expect(riskBadgeClass('HIGH')).toBe('badge-high');
    expect(riskBadgeClass('UNKNOWN')).toBe('badge-neutral');
  });
});
