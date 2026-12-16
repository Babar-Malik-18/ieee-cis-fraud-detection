import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter, withComponentInputBinding, withHashLocation, withNavigationErrorHandler } from '@angular/router';
import { routes } from './app.routes';
import { authInterceptor } from './core/auth.interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(withInterceptors([authInterceptor])),
    // Hash routing keeps deep links working on any static host (nginx, S3, GitHub Pages).
    provideRouter(
      routes,
      withComponentInputBinding(),
      withHashLocation(),
      // After a redeploy, an open tab may request lazy chunks that no longer exist:
      // reload once to fetch the new build instead of failing silently.
      withNavigationErrorHandler((error) => reloadOnStaleChunk(error.error)),
    ),
  ],
};

const RELOAD_KEY = 'fd_chunk_reload_at';
const RELOAD_COOLDOWN_MS = 60_000;

/** Reloads at most once per minute, so a genuinely missing chunk cannot cause a reload loop. */
function reloadOnStaleChunk(error: unknown): void {
  const message = error instanceof Error ? error.message : String(error);
  if (!/dynamically imported module|Loading chunk|module script/i.test(message)) {
    return;
  }
  const last = Number(sessionStorage.getItem(RELOAD_KEY) ?? 0);
  if (Date.now() - last > RELOAD_COOLDOWN_MS) {
    sessionStorage.setItem(RELOAD_KEY, String(Date.now()));
    location.reload();
  }
}
