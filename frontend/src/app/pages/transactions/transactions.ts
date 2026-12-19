import { Component, OnInit, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { apiErrorMessage } from '../../core/api-error';
import { LabelFilter, PageMeta, TransactionSummary } from '../../core/models';
import { Icon } from '../../shared/icon';

/**
 * Catalog of real IEEE-CIS transactions served by the PHP API (seeded from dataset/).
 */
@Component({
  selector: 'app-transactions',
  imports: [FormsModule, RouterLink, CurrencyPipe, Icon],
  templateUrl: './transactions.html',
})
export class Transactions implements OnInit {
  private readonly api = inject(ApiService);

  label: LabelFilter = 'all';
  search = '';

  readonly rows = signal<TransactionSummary[]>([]);
  readonly meta = signal<PageMeta>({ page: 1, per_page: 15, total: 0, pages: 1 });
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.load(1);
  }

  load(page: number): void {
    this.loading.set(true);
    this.error.set(null);
    this.api.transactions({ page, perPage: 15, label: this.label, q: this.search }).subscribe({
      next: (res) => {
        this.rows.set(res.data);
        this.meta.set(res.meta);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(apiErrorMessage(err, 'Could not load transactions.'));
        this.loading.set(false);
      },
    });
  }

  applyFilters(): void {
    this.load(1);
  }
}
