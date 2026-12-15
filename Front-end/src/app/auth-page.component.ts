import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormsModule, NgForm } from '@angular/forms';
import { finalize } from 'rxjs';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { API_URL } from './api.config';
import { ImageDirective } from './image.directive';
import { SpaceSkyComponent } from './space-sky.component';

@Component({
  selector: 'sg-auth-page',
  standalone: true,
  imports: [FormsModule, RouterLink, ImageDirective, SpaceSkyComponent],
  templateUrl: './auth-page.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AuthPageComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  readonly register = this.route.snapshot.data['mode'] === 'register';
  readonly submitted = signal(false);
  readonly error = signal('');
  readonly pending = signal(false);
  readonly passwordResetUrl = `${API_URL}/password-reset/`;
  readonly next = this.safeNext(this.route.snapshot.queryParamMap.get('next'));
  username = '';
  email = '';
  name = '';
  password = '';
  confirmPassword = '';

  submit(form: NgForm): void {
    this.error.set('');
    if (this.pending()) return;
    if (form.invalid) {
      form.control.markAllAsTouched();
      this.error.set('Preencha os campos corretamente. A senha do cadastro deve ter pelo menos 8 caracteres.');
      return;
    }
    if (this.register && this.password !== this.confirmPassword) {
      this.error.set('As senhas devem ser iguais.');
      return;
    }
    const payload = this.register
      ? { username: this.username, email: this.email, password: this.password,
          password_confirm: this.confirmPassword, first_name: this.name }
      : { username: this.username, password: this.password };
    const endpoint = this.register ? `${API_URL}/api/auth/register/` : `${API_URL}/api/token/`;
    this.pending.set(true);
    this.http.post<{ access: string; refresh: string }>(endpoint, payload).pipe(
      finalize(() => this.pending.set(false))
    ).subscribe({
      next: (tokens) => {
        localStorage.setItem('spacegames_access', tokens.access);
        localStorage.setItem('spacegames_refresh', tokens.refresh);
        this.submitted.set(true);
        void this.router.navigateByUrl(this.next || '/');
      },
      error: (response: { error?: Record<string, string | string[]> | string }) => {
        if (!this.register && typeof response.error === 'object' && response.error?.['code'] === 'no_active_account') {
          this.error.set('Usuário, e-mail ou senha inválidos.');
          return;
        }
        const detail = typeof response.error === 'string' ? response.error
          : Object.values(response.error || {}).flat().join(' ');
        this.error.set(detail || 'Não foi possível acessar sua conta. Tente novamente.');
      }
    });
  }

  private safeNext(next: string | null): string {
    return next && /^\/(?:profile|pc|retro|jogo|biblioteca|favoritos|carrinho)(?:[/?#]|$)/.test(next)
      && !next.includes('\\') ? next : '';
  }
}
