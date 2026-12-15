import { HttpErrorResponse } from '@angular/common/http';
import { apiErrorMessage } from './api-error';
import { resolveApiBaseUrl } from './app-config';

describe('resolveApiBaseUrl', () => {
  it('defaults to the same-origin /api proxy path', () => {
    expect(resolveApiBaseUrl({})).toBe('/api');
    expect(resolveApiBaseUrl({ __APP_CONFIG__: { apiBaseUrl: '  ' } })).toBe('/api');
  });

  it('uses the runtime-injected URL without trailing slashes', () => {
    expect(resolveApiBaseUrl({ __APP_CONFIG__: { apiBaseUrl: 'http://13.60.1.2:8000/api///' } })).toBe('http://13.60.1.2:8000/api');
  });
});

describe('apiErrorMessage', () => {
  it('explains network failures', () => {
    expect(apiErrorMessage(new HttpErrorResponse({ status: 0 }))).toContain('Cannot reach the PHP API');
  });

  it('surfaces the PHP error message and string details', () => {
    const err = new HttpErrorResponse({
      status: 422,
      error: { error: 'Validation failed.', details: { email: 'A valid email address is required.', retry_after_seconds: 5 } },
    });
    expect(apiErrorMessage(err)).toBe('Validation failed. A valid email address is required.');
  });

  it('falls back to a generic message with the status code', () => {
    expect(apiErrorMessage(new HttpErrorResponse({ status: 503, error: null }), 'Oops')).toBe('Oops (HTTP 503)');
  });
});
