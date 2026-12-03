import { inject } from '@angular/core';
import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { catchError, switchMap, throwError } from 'rxjs';
import { API_URL } from './api.config';
import { AuthSessionService } from './auth-session.service';

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const prefix = `${API_URL}/api/`;
  if (!request.url.startsWith(prefix) || request.url.startsWith(`${prefix}token/`)
      || request.url === `${prefix}auth/register/`) {
    return next(request);
  }

  const session = inject(AuthSessionService);
  const token = localStorage.getItem('spacegames_access');
  const authenticated = token
    ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
    : request;

  return next(authenticated).pipe(
    catchError((error: unknown) => {
      if (!(error instanceof HttpErrorResponse) || error.status !== 401) {
        return throwError(() => error);
      }
      const currentToken = localStorage.getItem('spacegames_access');
      if (currentToken && currentToken !== token) {
        return next(request.clone({ setHeaders: { Authorization: `Bearer ${currentToken}` } }));
      }
      if (!localStorage.getItem('spacegames_refresh')) {
        if (token) session.expireSession();
        return throwError(() => error);
      }
      return session.refreshAccessToken().pipe(
        switchMap((access) => next(request.clone({
          setHeaders: { Authorization: `Bearer ${access}` }
        })))
      );
    })
  );
};
