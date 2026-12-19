import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Observable } from 'rxjs';
import { apiErrorMessage } from '../../core/api-error';
import { AuthService } from '../../core/auth.service';
import { AuthResponse } from '../../core/models';
import { Icon } from '../../shared/icon';

/**
 * Analyst sign-in / registration against the PHP API.
 */
@Component({
  selector: 'app-login',
  imports: [FormsModule, Icon],
  templateUrl: './login.html',
})
export class Login {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly mode = signal<'login' | 'register'>('login');
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);
  readonly expired = this.route.snapshot.queryParamMap.has('expired');

  name = '';
  email = '';
  password = '';

  toggleMode(): void {
    this.mode.update((m) => (m === 'login' ? 'register' : 'login'));
    this.error.set(null);
  }

  submit(): void {
    this.error.set(null);
    if (!this.email.trim() || !this.password) {
      this.error.set('Email and password are required.');
      return;
    }
    if (this.mode() === 'register' && (!this.name.trim() || this.password.length < 8)) {
      this.error.set('Enter your name and a password of at least 8 characters.');
      return;
    }

    this.busy.set(true);
    const request$: Observable<AuthResponse> =
      this.mode() === 'login'
        ? this.auth.login(this.email.trim(), this.password)
        : this.auth.register(this.name.trim(), this.email.trim(), this.password);

    request$.subscribe({
      next: () => {
        this.busy.set(false);
        const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');
        void this.router.navigateByUrl(returnUrl?.startsWith('/') ? returnUrl : '/analyze');
      },
      error: (err: unknown) => {
        this.busy.set(false);
        this.error.set(apiErrorMessage(err, this.mode() === 'login' ? 'Sign-in failed.' : 'Registration failed.'));
      },
    });
  }
}
