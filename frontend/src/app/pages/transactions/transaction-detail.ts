import { Component, OnInit, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { apiErrorMessage } from '../../core/api-error';
import { PredictionRecord, TransactionDetail as TransactionDetailModel } from '../../core/models';
import { PredictionResult } from '../../shared/prediction-result';
import { Icon } from '../../shared/icon';

/**
 * One catalog record: all 68 features plus a one-click "run the model" action.
 */
@Component({
  selector: 'app-transaction-detail',
  imports: [RouterLink, CurrencyPipe, PredictionResult, Icon],
  templateUrl: './transaction-detail.html',
})
export class TransactionDetail implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);

  readonly transaction = signal<TransactionDetailModel | null>(null);
  readonly record = signal<PredictionRecord | null>(null);
  readonly loading = signal(true);
  readonly predicting = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.api.transaction(id).subscribe({
      next: ({ data }) => {
        this.transaction.set(data);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Transaction not found.'));
        this.loading.set(false);
      },
    });
  }

  featureEntries(tx: TransactionDetailModel): [string, string][] {
    return Object.entries(tx.features).map(([k, v]) => [k, v === null ? 'missing → median' : String(v)]);
  }

  runModel(): void {
    const tx = this.transaction();
    if (!tx) {
      return;
    }
    this.predicting.set(true);
    this.error.set(null);
    this.api.predict({ transaction_ref: tx.id }).subscribe({
      next: ({ data }) => {
        this.record.set(data);
        this.predicting.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Prediction failed.'));
        this.predicting.set(false);
      },
    });
  }
}
