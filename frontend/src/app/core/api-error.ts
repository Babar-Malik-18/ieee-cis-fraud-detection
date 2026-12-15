import { HttpErrorResponse } from '@angular/common/http';
import { ApiErrorBody } from './models';

/** Converts an HTTP error from the PHP API into a readable message. */
export function apiErrorMessage(err: unknown, fallback = 'Request failed. Please try again.'): string {
  if (err instanceof HttpErrorResponse) {
    if (err.status === 0) {
      return 'Cannot reach the PHP API. Check that the backend containers are running.';
    }
    const body = err.error as ApiErrorBody | null;
    if (body?.error) {
      const details = body.details ? Object.values(body.details).filter((v) => typeof v === 'string') : [];
      return details.length ? `${body.error} ${details.join(' ')}` : body.error;
    }
    return `${fallback} (HTTP ${err.status})`;
  }
  return err instanceof Error ? err.message : fallback;
}
