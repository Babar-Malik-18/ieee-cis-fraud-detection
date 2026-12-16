/**
 * auth.service.ts
 * Session state for the analyst: bearer token + user, persisted in localStorage.
 */

import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { API_BASE_URL } from './app-config';
import { AuthResponse, User } from './models';

const TOKEN_KEY = 'fd_token';
const USER_KEY = 'fd_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = inject(API_BASE_URL);

  private readonly tokenState = signal<string | null>(readStorage(TOKEN_KEY));
  private readonly userState = signal<User | null>(parseUser(readStorage(USER_KEY)));

  readonly user = this.userState.asReadonly();
  readonly isAuthenticated = computed(() => this.tokenState() !== null && this.userState() !== null);

  token(): string | null {
    return this.tokenState();
  }

  login(email: string, password: string): Observable<AuthResponse> {
    return this.http
      .post<AuthResponse>(`${this.baseUrl}/auth/login`, { email, password })
      .pipe(tap((res) => this.storeSession(res)));
  }

  register(name: string, email: string, password: string): Observable<AuthResponse> {
    return this.http
      .post<AuthResponse>(`${this.baseUrl}/auth/register`, { name, email, password })
      .pipe(tap((res) => this.storeSession(res)));
  }

  logout(): void {
    if (this.tokenState()) {
      // Best effort: revoke the token server-side; the local session is cleared regardless.
      this.http.post(`${this.baseUrl}/auth/logout`, {}).subscribe({ error: () => undefined });
    }
    this.clearSession();
  }

  clearSession(): void {
    this.tokenState.set(null);
    this.userState.set(null);
    removeStorage(TOKEN_KEY);
    removeStorage(USER_KEY);
  }

  private storeSession(res: AuthResponse): void {
    this.tokenState.set(res.token);
    this.userState.set(res.user);
    writeStorage(TOKEN_KEY, res.token);
    writeStorage(USER_KEY, JSON.stringify(res.user));
  }
}

function readStorage(key: string): string | null {
  try {
    return globalThis.localStorage?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string): void {
  try {
    globalThis.localStorage?.setItem(key, value);
  } catch {
    /* storage unavailable (private mode) - session stays in memory */
  }
}

function removeStorage(key: string): void {
  try {
    globalThis.localStorage?.removeItem(key);
  } catch {
    /* ignore */
  }
}

function parseUser(raw: string | null): User | null {
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}
