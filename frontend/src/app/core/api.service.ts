/**
 * api.service.ts
 * Typed client for the PHP backend REST API. The PHP API orchestrates the
 * Python ML inference microservice, so the UI never talks to Flask directly.
 */

import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, of, timeout } from 'rxjs';
import { FeatureValue } from '../feature-schema';
import { API_BASE_URL } from './app-config';
import {
  Decision,
  HealthResponse,
  LabelFilter,
  Page,
  PredictionRecord,
  StatsResponse,
  TransactionDetail,
  TransactionSummary,
} from './models';

export interface TransactionQuery {
  page?: number;
  perPage?: number;
  label?: LabelFilter;
  q?: string;
}

export type PredictionFilter = 'all' | 'fraud' | 'authentic';
export type DecisionFilter = 'all' | 'pending' | 'decided';

export interface PredictionQuery {
  page?: number;
  perPage?: number;
  prediction?: PredictionFilter;
  decision?: DecisionFilter;
}

export interface PredictionRequest {
  features?: Record<string, FeatureValue>;
  transaction_ref?: number;
}

export const OFFLINE_HEALTH: HealthResponse = {
  status: 'offline',
  service: 'PHP API unreachable',
  ml_service: { status: 'unknown', model_loaded: false },
};

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = inject(API_BASE_URL);

  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(`${this.baseUrl}/health`).pipe(
      timeout(6000),
      catchError(() => of(OFFLINE_HEALTH)),
    );
  }

  transactions(query: TransactionQuery = {}): Observable<Page<TransactionSummary>> {
    let params = new HttpParams()
      .set('page', String(query.page ?? 1))
      .set('per_page', String(query.perPage ?? 20))
      .set('label', query.label ?? 'all');
    if (query.q?.trim()) {
      params = params.set('q', query.q.trim());
    }
    return this.http.get<Page<TransactionSummary>>(`${this.baseUrl}/transactions`, { params });
  }

  transaction(id: number): Observable<{ data: TransactionDetail }> {
    return this.http.get<{ data: TransactionDetail }>(`${this.baseUrl}/transactions/${id}`);
  }

  predict(request: PredictionRequest): Observable<{ data: PredictionRecord }> {
    return this.http.post<{ data: PredictionRecord }>(`${this.baseUrl}/predictions`, request);
  }

  predictions(query: PredictionQuery = {}): Observable<Page<PredictionRecord>> {
    const params = new HttpParams()
      .set('page', String(query.page ?? 1))
      .set('per_page', String(query.perPage ?? 10))
      .set('prediction', query.prediction ?? 'all')
      .set('decision', query.decision ?? 'all');
    return this.http.get<Page<PredictionRecord>>(`${this.baseUrl}/predictions`, { params });
  }

  prediction(id: number): Observable<{ data: PredictionRecord }> {
    return this.http.get<{ data: PredictionRecord }>(`${this.baseUrl}/predictions/${id}`);
  }

  decide(id: number, decision: Decision, note?: string): Observable<{ data: PredictionRecord }> {
    return this.http.patch<{ data: PredictionRecord }>(`${this.baseUrl}/predictions/${id}/decision`, {
      decision,
      note: note ?? null,
    });
  }

  stats(): Observable<StatsResponse> {
    return this.http.get<StatsResponse>(`${this.baseUrl}/stats`);
  }
}
