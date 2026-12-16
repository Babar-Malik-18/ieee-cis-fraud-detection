import { Routes } from '@angular/router';
import { authGuard, guestGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'analyze' },
  {
    path: 'login',
    canActivate: [guestGuard],
    title: 'Sign in · Fraud Detection',
    loadComponent: () => import('./pages/login/login').then((m) => m.Login),
  },
  {
    path: 'analyze',
    canActivate: [authGuard],
    title: 'Analyze · Fraud Detection',
    loadComponent: () => import('./pages/analyze/analyze').then((m) => m.Analyze),
  },
  {
    path: 'transactions',
    canActivate: [authGuard],
    title: 'Catalog · Fraud Detection',
    loadComponent: () => import('./pages/transactions/transactions').then((m) => m.Transactions),
  },
  {
    path: 'transactions/:id',
    canActivate: [authGuard],
    title: 'Transaction · Fraud Detection',
    loadComponent: () => import('./pages/transactions/transaction-detail').then((m) => m.TransactionDetail),
  },
  {
    path: 'history',
    canActivate: [authGuard],
    title: 'History · Fraud Detection',
    loadComponent: () => import('./pages/history/history').then((m) => m.History),
  },
  { path: '**', redirectTo: 'analyze' },
];
