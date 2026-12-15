import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { Login } from './login';

describe('Login page', () => {
  let httpMock: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    httpMock = TestBed.inject(HttpTestingController);
  });

  it('validates required fields before calling the API', () => {
    const page = TestBed.createComponent(Login).componentInstance;
    page.submit();
    expect(page.error()).toBe('Email and password are required.');
    httpMock.expectNone('/api/auth/login');
  });

  it('registers and navigates to the analyzer', () => {
    const router = TestBed.inject(Router);
    const navigate = vi.spyOn(router, 'navigateByUrl').mockResolvedValue(true);
    const page = TestBed.createComponent(Login).componentInstance;

    page.toggleMode();
    page.name = 'Ana';
    page.email = 'ana@example.com';
    page.password = 'long-enough';
    page.submit();

    const req = httpMock.expectOne('/api/auth/register');
    expect(req.request.body).toEqual({ name: 'Ana', email: 'ana@example.com', password: 'long-enough' });
    req.flush({ user: { id: 1, name: 'Ana', email: 'ana@example.com', role: 'analyst', created_at: '' }, token: 't', expires_at: '' });
    expect(navigate).toHaveBeenCalledWith('/analyze');
  });

  it('shows the API error message on failed sign-in', () => {
    const page = TestBed.createComponent(Login).componentInstance;
    page.email = 'ana@example.com';
    page.password = 'wrong-pass';
    page.submit();
    httpMock.expectOne('/api/auth/login').flush({ error: 'Invalid email or password.' }, { status: 401, statusText: 'Unauthorized' });
    expect(page.error()).toBe('Invalid email or password.');
    expect(page.busy()).toBe(false);
  });
});
