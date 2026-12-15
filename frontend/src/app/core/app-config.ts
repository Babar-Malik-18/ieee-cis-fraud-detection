/**
 * app-config.ts
 * Runtime configuration injected by the container entrypoint into `env.js`
 * (window.__APP_CONFIG__), so the same image can target any PHP API URL.
 */

import { InjectionToken } from '@angular/core';

interface RuntimeConfig {
  apiBaseUrl?: string;
}

export const API_BASE_URL = new InjectionToken<string>('API_BASE_URL', {
  providedIn: 'root',
  factory: () => resolveApiBaseUrl(globalThis as { __APP_CONFIG__?: RuntimeConfig }),
});

/** Defaults to the same-origin `/api` path (nginx / dev-server proxy to the PHP backend). */
export function resolveApiBaseUrl(scope: { __APP_CONFIG__?: RuntimeConfig }): string {
  const configured = scope.__APP_CONFIG__?.apiBaseUrl?.trim();
  return (configured || '/api').replace(/\/+$/, '');
}
