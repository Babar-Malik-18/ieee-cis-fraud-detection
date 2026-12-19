/**
 * app.ts
 * Application shell: sidebar navigation, live service status (Angular -> PHP API -> ML service),
 * navigation and the routed page outlet.
 */

import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ApiService, OFFLINE_HEALTH } from './core/api.service';
import { AuthService } from './core/auth.service';
import { HealthResponse } from './core/models';
import { Icon } from './shared/icon';

const HEALTH_POLL_MS = 15000;

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, NgTemplateOutlet, Icon],
  templateUrl: './app.html',
})
export class App implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly auth = inject(AuthService);

  readonly health = signal<HealthResponse>(OFFLINE_HEALTH);
  readonly checking = signal(true);

  constructor() {
    const timer = setInterval(() => this.checkHealth(), HEALTH_POLL_MS);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }

  ngOnInit(): void {
    this.checkHealth();
  }

  checkHealth(): void {
    this.checking.set(true);
    this.api.health().subscribe((res) => {
      this.health.set(res);
      this.checking.set(false);
    });
  }

  statusText(h: HealthResponse): string {
    if (h.status === 'offline') {
      return 'PHP API offline';
    }
    const ml = h.ml_service.model_loaded ? 'ML model ready' : 'ML service offline';
    return `PHP API v${h.version ?? '?'} · ${ml}`;
  }

  initials(name: string): string {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    const letters = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? '?').slice(0, 2);
    return letters.toUpperCase();
  }

  /** Moves focus to the main region (the hash router would treat "#content" as a route). */
  skipToContent(event: Event): void {
    event.preventDefault();
    document.getElementById('content')?.focus();
  }

  logout(): void {
    this.auth.logout();
    void this.router.navigate(['/login']);
  }
}
