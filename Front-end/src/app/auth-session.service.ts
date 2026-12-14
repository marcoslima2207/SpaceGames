import { Injectable, inject } from '@angular/core';
import { HttpBackend, HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, catchError, finalize, map, shareReplay, throwError } from 'rxjs';
import { API_URL } from './api.config';

@Injectable({ providedIn: 'root' })
export class AuthSessionService {
  private readonly http = new HttpClient(inject(HttpBackend));
  private readonly router = inject(Router);
  private refreshRequest?: Observable<string>;

  refreshAccessToken(): Observable<string> {
    if (this.refreshRequest) return this.refreshRequest;
    const refresh = localStorage.getItem('spacegames_refresh');
    if (!refresh) return throwError(() => new Error('Faça login para continuar.'));

    this.refreshRequest = this.http.post<{ access: string; refresh?: string }>(
      `${API_URL}/api/token/refresh/`, { refresh }
    ).pipe(
      map((tokens) => {
        if (localStorage.getItem('spacegames_refresh') !== refresh) {
          throw new Error('A sessão foi alterada.');
        }
        localStorage.setItem('spacegames_access', tokens.access);
        if (tokens.refresh) localStorage.setItem('spacegames_refresh', tokens.refresh);
        return tokens.access;
      }),
      catchError((error: unknown) => {
        if (error instanceof HttpErrorResponse && [400, 401].includes(error.status)
            && localStorage.getItem('spacegames_refresh') === refresh) {
          this.expireSession();
        }
        return throwError(() => error);
      }),
      finalize(() => { this.refreshRequest = undefined; }),
      shareReplay({ bufferSize: 1, refCount: false })
    );
    return this.refreshRequest;
  }

  expireSession(): void {
    localStorage.removeItem('spacegames_access');
    localStorage.removeItem('spacegames_refresh');
    void this.router.navigateByUrl('/login');
  }

  logout(): void {
    const refresh = localStorage.getItem('spacegames_refresh');
    this.expireSession();
    if (refresh) this.http.post(`${API_URL}/api/auth/logout/`, { refresh }).subscribe({ error: () => {} });
  }
}
