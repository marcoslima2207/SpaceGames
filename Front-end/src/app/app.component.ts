import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { Router } from '@angular/router';
import { ImageDirective } from './image.directive';

@Component({
  selector: 'sg-root',
  standalone: true,
  imports: [FormsModule, RouterOutlet, RouterLink, RouterLinkActive, ImageDirective],
  templateUrl: './app.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AppComponent {
  query = '';
  private readonly router = inject(Router);
  readonly darkMode = signal(localStorage.getItem('spacegames_theme') !== 'light');
  search(): void {
    this.router.navigate(['/'], { queryParams: { q: this.query }, fragment: 'catalogo' });
  }

  toggleTheme(): void {
    this.darkMode.update((dark) => !dark);
    localStorage.setItem('spacegames_theme', this.darkMode() ? 'dark' : 'light');
  }

  isLoggedIn(): boolean {
    return Boolean(localStorage.getItem('spacegames_access'));
  }

  logout(): void {
    localStorage.removeItem('spacegames_access');
    localStorage.removeItem('spacegames_refresh');
    this.router.navigateByUrl('/login');
  }
}
