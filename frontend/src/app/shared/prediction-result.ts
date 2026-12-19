import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { NgClass } from '@angular/common';
import { PredictionResponse, RiskLevel } from '../feature-schema';
import { Label } from '../core/models';
import { Icon } from './icon';

/**
 * Renders one ML inference result: verdict, probability gauge, Saabas explanation
 * (with contribution bars) and the prevention recommendations (project novelty).
 */
@Component({
  selector: 'app-prediction-result',
  imports: [NgClass, Icon],
  templateUrl: './prediction-result.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PredictionResult {
  readonly result = input.required<PredictionResponse>();
  /** Optional ground-truth label when the input came from the dataset catalog. */
  readonly groundTruth = input<Label | null>(null);

  /** Largest absolute contribution, used to scale the explanation bars. */
  private readonly maxContribution = computed(() =>
    Math.max(0, ...this.result().explanation.map((item) => Math.abs(item.contribution))),
  );

  /** stroke-dashoffset for the 0..100 gauge arc (pathLength = 100). */
  readonly gaugeOffset = computed(() => Number((100 - this.result().fraud_probability * 100).toFixed(2)));

  riskBadgeClass(level: RiskLevel): string {
    return riskBadgeClass(level);
  }

  impactClass(impact: string): string {
    return impact === 'increases_risk' ? 'impact-danger' : 'impact-safe';
  }

  percent(value: number): string {
    return `${(value * 100).toFixed(2)}%`;
  }

  barWidth(contribution: number): string {
    const max = this.maxContribution();
    return max > 0 ? `${Math.round((Math.abs(contribution) / max) * 100)}%` : '0%';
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
