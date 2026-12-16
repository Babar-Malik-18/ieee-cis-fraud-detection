import { Component, input } from '@angular/core';
import { NgClass } from '@angular/common';
import { PredictionResponse, RiskLevel } from '../feature-schema';
import { Label } from '../core/models';

/**
 * Renders one ML inference result: prediction, probabilities, Saabas explanation
 * and the prevention recommendations (project novelty).
 */
@Component({
  selector: 'app-prediction-result',
  imports: [NgClass],
  templateUrl: './prediction-result.html',
})
export class PredictionResult {
  readonly result = input.required<PredictionResponse>();
  /** Optional ground-truth label when the input came from the dataset catalog. */
  readonly groundTruth = input<Label | null>(null);

  riskBadgeClass(level: RiskLevel): string {
    return riskBadgeClass(level);
  }

  impactClass(impact: string): string {
    return impact === 'increases_risk' ? 'impact-danger' : 'impact-safe';
  }

  percent(value: number): string {
    return `${(value * 100).toFixed(2)}%`;
  }
}

export function riskBadgeClass(level: RiskLevel | string): string {
  switch (level) {
    case 'CRITICAL':
      return 'badge-critical';
    case 'HIGH':
      return 'badge-high';
    case 'MEDIUM':
      return 'badge-medium';
    case 'LOW':
      return 'badge-low';
    default:
      return 'badge-neutral';
  }
}
