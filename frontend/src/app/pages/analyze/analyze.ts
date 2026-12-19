import { Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { DecimalPipe, NgClass, UpperCasePipe } from '@angular/common';
import { Subscription, catchError, concatMap, from, map, of } from 'rxjs';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { apiErrorMessage } from '../../core/api-error';
import { PredictionRecord } from '../../core/models';
import {
  CustomDataError,
  CustomRow,
  MAX_CUSTOM_ROWS,
  ParsedCustomData,
  buildTemplateCsv,
  parseCustomData,
  summariseBatch,
} from '../../core/custom-data';
import {
  ALLOWED_CATEGORIES,
  AUTHENTIC_SAMPLE,
  FEATURE_MEDIANS,
  FRAUD_SAMPLE,
  FeatureValue,
} from '../../feature-schema';
import { PredictionResult, riskBadgeClass } from '../../shared/prediction-result';
import { Icon } from '../../shared/icon';

type FormTab = 'core' | 'identity' | 'velocity' | 'timing' | 'match' | 'advanced';
type Preset = 'authentic' | 'fraud' | 'default' | 'catalog' | 'custom';

const MAX_UPLOAD_BYTES = 2 * 1024 * 1024;

export interface BatchRow {
  row: CustomRow;
  predictionId?: number;
  prediction?: 'FRAUD' | 'AUTHENTIC';
  probability?: number;
  riskLevel?: string;
  error?: string;
}

/**
 * Manual transaction analysis: the analyst edits any of the 68 model features and
 * submits them to the PHP API, which runs the ML model and stores the result.
 */
@Component({
  selector: 'app-analyze',
  imports: [FormsModule, RouterLink, DecimalPipe, NgClass, UpperCasePipe, PredictionResult, Icon],
  templateUrl: './analyze.html',
})
export class Analyze implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);
  private batchSub: Subscription | null = null;

  readonly maxRows = MAX_CUSTOM_ROWS;
  readonly riskBadgeClass = riskBadgeClass;

  readonly categories = ALLOWED_CATEGORIES;
  readonly countFeatures = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14];
  readonly deltaFeatures = [1, 2, 3, 4, 5, 10, 11, 15];
  readonly matchFeatures = [1, 2, 3, 4, 5, 6, 7, 8, 9];
  readonly identityFeatures = ['01', '02', '03', '05', '06', '09', '11', '13', '17', '19', '20'];

  activeTab: FormTab = 'core';
  formData: Record<string, FeatureValue> = {};

  readonly activePreset = signal<Preset>('authentic');
  readonly catalogRef = signal<number | null>(null);
  readonly isLoading = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly record = signal<PredictionRecord | null>(null);

  // "Your own data": pasted/uploaded JSON or CSV
  customText = '';
  readonly customFileName = signal<string | null>(null);
  readonly customParsed = signal<ParsedCustomData | null>(null);
  readonly customError = signal<string | null>(null);
  readonly customRowIndex = signal<number | null>(null);
  readonly batchResults = signal<BatchRow[]>([]);
  readonly batchRunning = signal(false);
  readonly batchDone = computed(() => this.batchResults().filter((r) => r.prediction || r.error).length);
  readonly batchSummary = computed(() =>
    summariseBatch(this.batchResults().map((r) => ({ label: r.row.label, prediction: r.prediction, probability: r.probability, error: r.error }))),
  );

  constructor() {
    this.destroyRef.onDestroy(() => this.batchSub?.unsubscribe());
  }

  ngOnInit(): void {
    const ref = Number(this.route.snapshot.queryParamMap.get('ref'));
    if (Number.isInteger(ref) && ref > 0) {
      this.loadCatalogRecord(ref);
    } else {
      this.loadPreset('authentic');
    }
  }

  loadPreset(type: Exclude<Preset, 'catalog'>): void {
    this.activePreset.set(type);
    this.catalogRef.set(null);
    this.errorMessage.set(null);
    this.customRowIndex.set(null);

    if (type === 'custom') {
      // Keep the current form; the import panel opens below the presets.
      return;
    }

    if (type === 'authentic') {
      this.formData = { ...AUTHENTIC_SAMPLE };
    } else if (type === 'fraud') {
      this.formData = { ...FRAUD_SAMPLE };
    } else {
      this.formData = {
        ...FEATURE_MEDIANS,
        product_cd: 'W',
        card4: 'visa',
        card6: 'debit',
        device_type: 'desktop',
        purchaser_email_domain: 'gmail.com',
        recipient_email_domain: 'missing',
      };
    }
    this.syncLogAmount();
  }

  loadCatalogRecord(id: number): void {
    this.isLoading.set(true);
    this.api.transaction(id).subscribe({
      next: ({ data }) => {
        this.formData = { ...data.features };
        this.activePreset.set('catalog');
        this.catalogRef.set(data.id);
        this.isLoading.set(false);
      },
      error: (err: unknown) => {
        this.errorMessage.set(apiErrorMessage(err, 'Could not load catalog transaction.'));
        this.loadPreset('authentic');
        this.isLoading.set(false);
      },
    });
  }

  syncLogAmount(): void {
    const amt = Number(this.formData['transaction_amt'] ?? 0);
    if (amt >= 0) {
      this.formData['log_amt'] = Number(Math.log(1 + amt).toFixed(4));
    }
  }

  setTab(tab: FormTab): void {
    this.activeTab = tab;
  }

  analyzeTransaction(): void {
    this.errorMessage.set(null);
    this.batchResults.set([]);
    const amount = this.formData['transaction_amt'];
    if (amount === null || amount === undefined || amount === '' || Number.isNaN(Number(amount)) || Number(amount) < 0) {
      this.errorMessage.set('Please provide a valid, non-negative transaction amount.');
      return;
    }

    this.isLoading.set(true);
    const ref = this.catalogRef();
    this.api.predict(ref ? { transaction_ref: ref, features: this.formData } : { features: this.formData }).subscribe({
      next: ({ data }) => {
        this.record.set(data);
        this.isLoading.set(false);
      },
      error: (err: unknown) => {
        this.errorMessage.set(apiErrorMessage(err, 'Prediction failed.'));
        this.isLoading.set(false);
      },
    });
  }

  // ---------------------------------------------------------------- your own data

  onCustomFile(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) {
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      this.customError.set('File is larger than 2 MB. Upload at most ' + MAX_CUSTOM_ROWS + ' rows at a time.');
      return;
    }
    file.text().then(
      (text) => {
        this.customText = text;
        this.customFileName.set(file.name);
        this.parseCustom();
      },
      () => this.customError.set('Could not read the file.'),
    );
  }

  parseCustom(): void {
    this.customError.set(null);
    this.customParsed.set(null);
    this.customRowIndex.set(null);
    this.batchResults.set([]);
    try {
      const parsed = parseCustomData(this.customText);
      this.customParsed.set(parsed);
      if (parsed.rows.length === 1) {
        this.loadCustomRow(parsed.rows[0]);
      }
    } catch (err) {
      this.customError.set(err instanceof CustomDataError ? err.message : 'Could not parse the data.');
    }
  }

  clearCustom(): void {
    this.cancelBatch();
    this.customText = '';
    this.customFileName.set(null);
    this.customParsed.set(null);
    this.customError.set(null);
    this.customRowIndex.set(null);
    this.batchResults.set([]);
  }

  /** Put one imported row into the form so it can be inspected, edited and analysed. */
  loadCustomRow(row: CustomRow): void {
    this.formData = { ...row.features };
    this.activePreset.set('custom');
    this.catalogRef.set(null);
    this.customRowIndex.set(row.index);
    this.record.set(null);
    this.errorMessage.set(null);
  }

  /** Score every imported row through the PHP API (each result is saved to History). */
  analyzeAll(): void {
    const parsed = this.customParsed();
    if (!parsed || this.batchRunning()) {
      return;
    }
    this.record.set(null);
    this.customRowIndex.set(null);
    this.batchResults.set(parsed.rows.map((row) => ({ row })));
    this.batchRunning.set(true);

    this.batchSub = from(parsed.rows)
      .pipe(
        concatMap((row) =>
          this.api.predict({ features: row.features }).pipe(
            map(({ data }): BatchRow => ({
              row,
              predictionId: data.id,
              prediction: data.prediction,
              probability: data.fraud_probability,
              riskLevel: data.risk_level,
            })),
            catchError((err: unknown) => of<BatchRow>({ row, error: apiErrorMessage(err, 'Prediction failed.') })),
          ),
        ),
      )
      .subscribe({
        next: (result) =>
          this.batchResults.update((list) => list.map((r) => (r.row.index === result.row.index ? result : r))),
        complete: () => this.batchRunning.set(false),
      });
  }

  cancelBatch(): void {
    this.batchSub?.unsubscribe();
    this.batchSub = null;
    this.batchRunning.set(false);
  }

  downloadTemplate(): void {
    const csv = buildTemplateCsv([
      { features: AUTHENTIC_SAMPLE, label: 0 },
      { features: FRAUD_SAMPLE, label: 1 },
    ]);
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'fraud-analysis-template.csv';
    link.click();
    URL.revokeObjectURL(url);
  }
}
