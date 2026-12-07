import { ChangeDetectionStrategy, Component, ElementRef, HostListener, inject, viewChild } from '@angular/core';
import { NavigationEnd, Router, RouterLink } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { filter, map } from 'rxjs';
import { AuthSessionService } from './auth-session.service';

@Component({
  selector: 'sg-profile-menu',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './profile-menu.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ProfileMenuComponent {
  private readonly router = inject(Router);
  private readonly authSession = inject(AuthSessionService);
  private readonly profileMenu = viewChild.required<ElementRef<HTMLDetailsElement>>('profileMenu');
  readonly isLoggedIn = toSignal(this.router.events.pipe(
    filter(event => event instanceof NavigationEnd),
    map(() => Boolean(localStorage.getItem('spacegames_access')))
  ), { initialValue: Boolean(localStorage.getItem('spacegames_access')) });

  closeProfileMenu(): void {
    this.profileMenu().nativeElement.open = false;
  }

  @HostListener('document:pointerdown', ['$event.target'])
  closeProfileMenuOutside(target: EventTarget | null): void {
    const menu = this.profileMenu().nativeElement;
    if (menu.open && target instanceof Node && !menu.contains(target)) {
      this.closeProfileMenu();
    }
  }

  dismissProfileMenu(event: Event): void {
    const menu = this.profileMenu().nativeElement;
    if (!menu.open) return;
    event.preventDefault();
    this.closeProfileMenu();
    menu.querySelector('summary')?.focus();
  }

  logout(): void {
    this.closeProfileMenu();
    this.authSession.expireSession();
  }
}
