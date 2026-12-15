import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { AuthService } from './auth.service';
import { authInterceptor } from './auth.interceptor';
import { AuthResponse } from './models';

const SESSION: AuthResponse = {
  user: { id: 1, name: 'Ana Lyst', email: 'ana@example.com', role: 'analyst', created_at: '2026-12-16T00:00:00+00:00' },
  token: 'a'.repeat(64),
  expires_at: '2026-12-16T12:00:00+00:00',
};

describe('AuthService + authInterceptor', () => {
  let auth: AuthService;
  let http: HttpClient;
  let httpMock: HttpTestingController;
  let router: Router;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([authInterceptor])), provideHttpClientTesting(), provideRouter([])],
    });
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpClient);
    httpMock = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
  });

  afterEach(() => httpMock.verify());

  function signIn(): void {
    auth.login('ana@example.com', 'secret-pass').subscribe();
    const req = httpMock.expectOne('/api/auth/login');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: 'ana@example.com', password: 'secret-pass' });
    req.flush(SESSION);
  }

  it('stores the session after login', () => {
    expect(auth.isAuthenticated()).toBe(false);
    signIn();
    expect(auth.isAuthenticated()).toBe(true);
    expect(auth.user()?.name).toBe('Ana Lyst');
    expect(localStorage.getItem('fd_token')).toBe(SESSION.token);
  });

  it('attaches the bearer token to API calls only', () => {
    signIn();
    http.get('/api/predictions').subscribe();
    expect(httpMock.expectOne('/api/predictions').request.headers.get('Authorization')).toBe(`Bearer ${SESSION.token}`);

    http.get('https://example.org/other').subscribe();
    expect(httpMock.expectOne('https://example.org/other').request.headers.has('Authorization')).toBe(false);
  });

  it('clears the session and redirects to login on 401', () => {
    signIn();
    const navigate = vi.spyOn(router, 'navigate').mockResolvedValue(true);
    http.get('/api/predictions').subscribe({ error: () => undefined });
    httpMock.expectOne('/api/predictions').flush({ error: 'expired' }, { status: 401, statusText: 'Unauthorized' });

    expect(auth.isAuthenticated()).toBe(false);
    expect(navigate).toHaveBeenCalledWith(['/login'], { queryParams: { expired: 1 } });
  });

  it('logout revokes the token server-side and clears local state', () => {
    signIn();
    auth.logout();
    httpMock.expectOne('/api/auth/logout').flush(null, { status: 204, statusText: 'No Content' });
    expect(auth.isAuthenticated()).toBe(false);
    expect(localStorage.getItem('fd_token')).toBeNull();
  });
});
