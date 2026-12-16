import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ApiService } from './api.service';
import { HealthResponse } from './models';

describe('ApiService', () => {
  let api: ApiService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    api = TestBed.inject(ApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpMock.verify());

  it('requests the catalog with pagination, label filter and search', () => {
    api.transactions({ page: 2, perPage: 15, label: 'fraud', q: ' 3010 ' }).subscribe();
    const req = httpMock.expectOne((r) => r.url === '/api/transactions');
    expect(req.request.params.get('page')).toBe('2');
    expect(req.request.params.get('per_page')).toBe('15');
    expect(req.request.params.get('label')).toBe('fraud');
    expect(req.request.params.get('q')).toBe('3010');
    req.flush({ data: [], meta: { page: 2, per_page: 15, total: 0, pages: 1 } });
  });

  it('requests a filtered page of prediction history', () => {
    api.predictions({ page: 3, perPage: 25, prediction: 'fraud', decision: 'pending' }).subscribe();
    const req = httpMock.expectOne((r) => r.url === '/api/predictions');
    expect(req.request.params.get('page')).toBe('3');
    expect(req.request.params.get('per_page')).toBe('25');
    expect(req.request.params.get('prediction')).toBe('fraud');
    expect(req.request.params.get('decision')).toBe('pending');
    req.flush({ data: [], meta: { page: 3, per_page: 25, total: 0, pages: 1 } });
  });

  it('reports the API as offline instead of throwing when health fails', () => {
    let result: HealthResponse | undefined;
    api.health().subscribe((h) => (result = h));
    httpMock.expectOne('/api/health').error(new ProgressEvent('network'));
    expect(result?.status).toBe('offline');
    expect(result?.ml_service.model_loaded).toBe(false);
  });

  it('submits catalog predictions by reference and decisions with notes', () => {
    api.predict({ transaction_ref: 7 }).subscribe();
    const predict = httpMock.expectOne('/api/predictions');
    expect(predict.request.method).toBe('POST');
    expect(predict.request.body).toEqual({ transaction_ref: 7 });
    predict.flush({ data: {} });

    api.decide(3, 'BLOCKED', 'issuer confirmed').subscribe();
    const decide = httpMock.expectOne('/api/predictions/3/decision');
    expect(decide.request.method).toBe('PATCH');
    expect(decide.request.body).toEqual({ decision: 'BLOCKED', note: 'issuer confirmed' });
    decide.flush({ data: {} });
  });
});
