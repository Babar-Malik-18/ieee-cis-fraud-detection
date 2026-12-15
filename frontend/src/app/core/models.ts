/**
 * models.ts
 * TypeScript contracts for the PHP backend REST API (see backend-php/src/Application.php).
 */

import { FeatureValue, PredictionResponse, RiskLevel } from '../feature-schema';

export interface User {
  id: number;
  name: string;
  email: string;
  role: string;
  created_at: string;
}

export interface AuthResponse {
  user: User;
  token: string;
  expires_at: string;
}

export type Label = 'FRAUD' | 'AUTHENTIC';
export type LabelFilter = 'all' | 'fraud' | 'authentic';

export interface TransactionSummary {
  id: number;
  transaction_id: number;
  label: Label;
  amount: number;
  product_cd: string | null;
  card4: string | null;
  card6: string | null;
  purchaser_email_domain: string | null;
  device_type: string | null;
  hour_of_day: number | null;
}

export interface TransactionDetail extends TransactionSummary {
  features: Record<string, FeatureValue>;
}

export interface PageMeta {
  page: number;
  per_page: number;
  total: number;
  pages: number;
}

export interface Page<T> {
  data: T[];
  meta: PageMeta;
}

export type Decision = 'APPROVED' | 'BLOCKED' | 'ESCALATED';

export interface PredictionRecord {
  id: number;
  transaction_ref: number | null;
  transaction_id: number | null;
  ground_truth: Label | null;
  amount: number | null;
  prediction: Label;
  fraud_probability: number;
  risk_level: RiskLevel;
  decision: Decision | null;
  decision_note: string | null;
  created_at: string;
  decided_at: string | null;
  input?: Record<string, FeatureValue>;
  result?: PredictionResponse;
}

export interface HealthResponse {
  status: 'ok' | 'degraded' | 'offline';
  service: string;
  version?: string;
  php_version?: string;
  database?: string;
  catalog_records?: number;
  ml_service: {
    status: string;
    model_loaded: boolean;
    model_type?: string | null;
    features_count?: number | null;
    error?: string;
  };
}

export interface StatsResponse {
  catalog: { total: number; fraud: number; authentic: number };
  predictions: { total: number; fraud_predicted: number; decided: number };
}

export interface ApiErrorBody {
  error?: string;
  details?: Record<string, string | number>;
}
