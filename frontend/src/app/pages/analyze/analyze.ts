import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { apiErrorMessage } from '../../core/api-error';
import { PredictionRecord } from '../../core/models';
import {
  ALLOWED_CATEGORIES,
  AUTHENTIC_SAMPLE,
  FEATURE_MEDIANS,
  FRAUD_SAMPLE,
  FeatureValue,
} from '../../feature-schema';
import { PredictionResult } from '../../shared/prediction-result';

type FormTab = 'core' | 'identity' | 'velocity' | 'timing' | 'match' | 'advanced';
type Preset = 'authentic' | 'fraud' | 'default' | 'catalog';

/**
 * Manual transaction analysis: the analyst edits any of the 68 model features and
 * submits them to the PHP API, which runs the ML model and stores the result.
 */
@Component({
  selector: 'app-analyze',
  imports: [FormsModule, RouterLink, PredictionResult],
  templateUrl: './analyze.html',
})
export class Analyze implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);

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
}
