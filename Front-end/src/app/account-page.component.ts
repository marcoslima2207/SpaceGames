import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe, NgTemplateOutlet, UpperCasePipe } from '@angular/common';
import { ActivatedRoute, Router, RouterLink, RouterLinkActive } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { finalize, Subscription } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { PilotPortraitComponent } from './pilot-portrait.component';
import { GameBackdropComponent, GameBackdropScene } from './game-backdrop.component';
import { SpaceSkyComponent } from './space-sky.component';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';
import { AccountSummary, Game, GamesService, Pilot, gameRoute } from './games.service';
import { AuthSessionService } from './auth-session.service';
import { ProfileCollectionComponent } from './profile-collection.component';

const ACCOUNT_BACKGROUNDS: Partial<Record<string, GameBackdropScene>> = {
  biblioteca: 'library',
  favoritos: 'favorites',
  carrinho: 'cart',
};

@Component({
  selector: 'sg-account-page',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, UpperCasePipe, DatePipe, DecimalPipe, NgTemplateOutlet, FormsModule, ImageDirective, SpaceSkyComponent, GameBackdropComponent, PilotPortraitComponent, ProfileCollectionComponent],
  templateUrl: './account-page.component.html',
  styleUrl: './account-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AccountPageComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly gamesService = inject(GamesService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly session = inject(AuthSessionService);
  readonly currentUrl = inject(Router).url;
  private accountRequest?: Subscription;
  readonly accountLoading = signal(false);
  readonly accountError = signal(false);
  readonly mode = this.route.snapshot.data['mode'] as string;
  readonly tab = (this.route.snapshot.data['tab'] || 'overview') as 'overview' | 'pc' | 'retro' | 'favorites' | 'downloads' | 'settings';
  readonly area = this.route.snapshot.data['area'] as 'pc' | 'retro' | undefined;
  readonly tabs = [
    { path: '/profile', label: 'Visão geral' }, { path: '/profile/pc', label: 'Meus jogos de PC' },
    { path: '/profile/retro', label: 'Meus jogos retrô' }, { path: '/profile/favorites', label: 'Favoritos' },
    { path: '/profile/downloads', label: 'Histórico de downloads' }, { path: '/profile/settings', label: 'Configurações' }
  ];
  readonly activityLabels = { library: 'Biblioteca', favorite: 'Favorito', review: 'Avaliação', download: 'Download' };
  readonly backgroundScene = ACCOUNT_BACKGROUNDS[this.mode];
  readonly games = signal<Game[]>([]);
  readonly account = signal<AccountSummary | undefined>(undefined);
  readonly authenticated = signal(Boolean(localStorage.getItem('spacegames_access')));
  readonly message = signal('');
  readonly checkingOut = signal(false);
  readonly editingProfile = signal(false);
  readonly savingProfile = signal(false);
  readonly profileError = signal('');
  readonly equippingPilot = signal<string | null>(null);
  readonly pilotMessage = signal('');
  readonly pilotError = signal('');
  readonly selectedAvatar = signal<File | null>(null);
  readonly removeAvatar = signal(false);
  readonly bannerFile = signal<File | null>(null);
  readonly removeBanner = signal(false);
  readonly passwordError = signal('');
  readonly changingPassword = signal(false);
  profileName = '';
  profileBio = '';
  oldPassword = '';
  newPassword = '';
  confirmPassword = '';
  confirmSimulation = false;
  readonly title = this.mode === 'biblioteca' ? 'Minha biblioteca' : this.mode === 'favoritos' ? 'Meus favoritos' : this.mode === 'perfil' ? 'Meu perfil' : 'Seu carrinho';
  readonly description = this.mode === 'biblioteca' ? 'Tudo o que você já conquistou, em um só lugar.' : this.mode === 'favoritos' ? 'Os jogos que você quer acompanhar de perto.' : this.mode === 'perfil' ? 'Sua identidade e seu histórico no SpaceGames.' : 'Sua próxima sessão começa aqui.';

  ngOnInit(): void {
    if (!this.authenticated()) return;
    this.loadAccount();
  }

  editProfile(): void {
    this.profileName = this.account()?.user.first_name || '';
    this.profileBio = this.account()?.user.bio || '';
    this.bannerFile.set(null);
    this.removeBanner.set(false);
    this.selectedAvatar.set(null);
    this.removeAvatar.set(false);
    this.profileError.set('');
    this.message.set('');
    this.editingProfile.set(true);
  }

  selectBanner(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.item(0);
    input.value = '';
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      this.profileError.set('O banner deve ter até 5 MB.');
      return;
    }
    this.bannerFile.set(file);
    this.removeBanner.set(false);
    this.profileError.set('');
  }

  changePassword(): void {
    if (this.changingPassword()) return;
    this.passwordError.set('');
    this.changingPassword.set(true);
    this.gamesService.changePassword(this.oldPassword, this.newPassword, this.confirmPassword).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.changingPassword.set(false))
    ).subscribe({
      next: () => this.session.logout(),
      error: response => this.passwordError.set(
        Object.values(response.error || {}).flat().join(' ') || 'Não foi possível alterar a senha.'
      )
    });
  }

  selectAvatar(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.item(0);
    if (!file) return;
    input.value = '';
    if (file.size > 5 * 1024 * 1024) {
      this.profileError.set('A imagem deve ter até 5 MB.');
      return;
    }
    this.profileError.set('');
    this.selectedAvatar.set(file);
    this.removeAvatar.set(false);
  }

  clearAvatar(): void {
    this.selectedAvatar.set(null);
    const user = this.account()?.user;
    this.removeAvatar.set(Boolean(user?.avatar_url || user?.pilot));
    this.profileError.set('');
  }

  saveProfile(): void {
    if (this.savingProfile()) return;
    this.savingProfile.set(true);
    this.profileError.set('');
    this.gamesService.updateAccount(
      this.profileName, this.selectedAvatar(), this.removeAvatar(), this.profileBio, this.bannerFile(), this.removeBanner()
    ).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.savingProfile.set(false))
    ).subscribe({
      next: account => {
        this.account.set(account);
        this.editingProfile.set(false);
        this.message.set('Perfil atualizado.');
      },
      error: response => {
        const errors = response.error;
        this.profileError.set(errors?.avatar?.[0] || errors?.banner?.[0] || errors?.bio?.[0] || errors?.first_name?.[0] || errors?.detail
          || 'Não foi possível salvar o perfil. Tente novamente.');
      }
    });
  }

  equipPilot(pilot: Pilot): void {
    const profile = this.account();
    if (!profile?.progress || profile.progress.level < pilot.level || profile.user.pilot?.id === pilot.id
      || this.equippingPilot() || this.editingProfile()) return;
    this.equippingPilot.set(pilot.id);
    this.pilotMessage.set('');
    this.pilotError.set('');
    this.gamesService.equipPilot(pilot.id).pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.equippingPilot.set(null))
    ).subscribe({
      next: account => {
        this.account.set(account);
        this.pilotMessage.set(pilot.name + ' equipado.');
      },
      error: response => this.pilotError.set(response.error?.detail || 'Não foi possível equipar o avatar. Tente novamente.'),
    });
  }

  removeFromCart(itemId: number): void {
    this.gamesService.removeFromCart(itemId).subscribe(() => this.loadAccount());
  }

  checkout(): void {
    if (this.checkingOut()) return;
    this.message.set('');
    if (!this.confirmSimulation) {
      this.message.set('Confirme a simulação de compra para continuar.');
      return;
    }
    this.checkingOut.set(true);
    this.gamesService.checkout(this.confirmSimulation).pipe(
      finalize(() => this.checkingOut.set(false))
    ).subscribe({
      next: () => {
        this.confirmSimulation = false;
        this.message.set('Simulação concluída. Os jogos estão na sua biblioteca.');
        this.loadAccount();
      },
      error: (response: { error?: { detail?: string } }) => {
        this.message.set(response.error?.detail || 'Não foi possível concluir a simulação.');
      }
    });
  }

  loadAccount(): void {
    this.accountRequest?.unsubscribe();
    this.accountLoading.set(true);
    this.accountError.set(false);
    this.accountRequest = this.gamesService.getAccountSummary().pipe(
      takeUntilDestroyed(this.destroyRef),
      finalize(() => this.accountLoading.set(false))
    ).subscribe({
      next: (account) => {
        this.account.set(account);
        const games = this.mode === 'biblioteca' ? account.biblioteca : this.mode === 'favoritos' ? account.favoritos
          : this.mode === 'perfil' ? [] : account.carrinho.map((item) => item.jogo);
        this.games.set(this.area ? games.filter(game => !!game.plataforma_slug === (this.area === 'retro')) : games);
      },
      error: (response: { status?: number }) => {
        if (response.status === 401) {
          this.authenticated.set(false);
          this.account.set(undefined);
          this.games.set([]);
        } else {
          this.accountError.set(true);
        }
      }
    });
  }
  imageUrl = gameImageUrl;
  gameRoute = gameRoute;
}
