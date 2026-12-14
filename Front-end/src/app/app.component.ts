import { ChangeDetectionStrategy, Component, HostListener, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { NavigationEnd, Router } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { filter, map } from 'rxjs';
import { ProfileMenuComponent } from './profile-menu.component';
import { ImageDirective } from './image.directive';

@Component({
  selector: 'sg-root',
  standalone: true,
  imports: [FormsModule, RouterOutlet, RouterLink, RouterLinkActive, ImageDirective, ProfileMenuComponent],
  templateUrl: './app.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AppComponent {
  query = '';
  private readonly router = inject(Router);
  readonly retro = toSignal(this.router.events.pipe(
    filter(event => event instanceof NavigationEnd),
    map(event => /^\/retro(?:[/?#]|$)/.test(event.urlAfterRedirects))
  ), { initialValue: /^\/retro(?:[/?#]|$)/.test(this.router.url) });
  readonly darkMode = signal(localStorage.getItem('spacegames_theme') !== 'light');
  search(): void {
    const area = this.retro() ? '/retro/games' : '/pc/games';
    void this.router.navigate([area], { queryParams: { q: this.query }, fragment: this.retro() ? undefined : 'catalogo' });
  }

  toggleTheme(): void {
    this.darkMode.update((dark) => !dark);
    localStorage.setItem('spacegames_theme', this.darkMode() ? 'dark' : 'light');
  }

  @HostListener('window:storage', ['$event'])
  onSessionChange(event: StorageEvent): void {
    if (event.key === 'spacegames_access' && event.oldValue && !event.newValue) {
      void this.router.navigateByUrl('/login');
    }
  }
}
