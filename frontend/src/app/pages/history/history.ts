import { Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, DecisionFilter, PredictionFilter } from '../../core/api.service';
import { apiErrorMessage } from '../../core/api-error';
import { Decision, PageMeta, PredictionRecord, StatsResponse } from '../../core/models';
import { PredictionResult, riskBadgeClass } from '../../shared/prediction-result';
import { Icon } from '../../shared/icon';

/**
 * The analyst's stored predictions and the decision workflow (approve / block / escalate).
 */
@Component({
  selector: 'app-history',
  imports: [FormsModule, RouterLink, DatePipe, DecimalPipe, NgClass, PredictionResult, Icon],
  templateUrl: './history.html',
})
export class History implements OnInit {
  private readonly api = inject(ApiService);

  readonly decisions: Decision[] = ['APPROVED', 'BLOCKED', 'ESCALATED'];
  readonly riskBadgeClass = riskBadgeClass;

  readonly pageSizes = [10, 25, 50];

  readonly items = signal<PredictionRecord[]>([]);
  readonly meta = signal<PageMeta | null>(null);
  readonly stats = signal<StatsResponse | null>(null);
  readonly selected = signal<PredictionRecord | null>(null);
  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  note = '';
  predictionFilter: PredictionFilter = 'all';
  decisionFilter: DecisionFilter = 'all';
  perPage = 10;

  ngOnInit(): void {
    this.refresh();
  }

  refresh(): void {
    this.load(this.meta()?.page ?? 1);
    this.loadStats();
  }

  applyFilters(): void {
    this.load(1);
  }

  load(page: number): void {
    this.loading.set(true);
    this.error.set(null);
    this.api
      .predictions({ page, perPage: this.perPage, prediction: this.predictionFilter, decision: this.decisionFilter })
      .subscribe({
      next: ({ data, meta }) => {
        // A deleted/filtered-out tail can leave us past the last page: step back once.
        if (data.length === 0 && meta.total > 0 && page > meta.pages) {
          this.load(meta.pages);
          return;
        }
        this.items.set(data);
        this.meta.set(meta);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Could not load history.'));
        this.loading.set(false);
      },
    });
  }

  private loadStats(): void {
    this.api.stats().subscribe({ next: (s) => this.stats.set(s), error: () => this.stats.set(null) });
  }

  open(item: PredictionRecord): void {
    this.error.set(null);
    this.api.prediction(item.id).subscribe({
      next: ({ data }) => {
        this.selected.set(data);
        this.note = data.decision_note ?? '';
      },
      error: (err: unknown) => this.error.set(apiErrorMessage(err, 'Could not load prediction.')),
    });
  }

  decide(decision: Decision): void {
    const current = this.selected();
    if (!current) {
      return;
    }
    this.saving.set(true);
    this.api.decide(current.id, decision, this.note.trim() || undefined).subscribe({
      next: ({ data }) => {
        this.selected.set(data);
        this.items.update((list) => list.map((p) => (p.id === data.id ? { ...p, decision: data.decision, decided_at: data.decided_at } : p)));
        this.saving.set(false);
        this.loadStats();
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Could not save decision.'));
        this.saving.set(false);
      },
    });
  }
}
