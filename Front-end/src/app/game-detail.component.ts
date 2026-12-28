import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Observable, catchError, forkJoin, of, switchMap } from 'rxjs';
import { AccountSummary, Game, GamesService, Review, gameRoute } from './games.service';
import { API_URL } from './api.config';
import { repairCatalogText } from './catalog-text';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';
import { findGameplayAlbum } from './gameplay-gallery/gameplay-catalog';
import { GameplayGalleryComponent } from './gameplay-gallery/gameplay-gallery.component';

type DetailTab = 'about' | 'reviews';
type AccountAction = 'favorite' | 'library' | 'cart';

@Component({
  selector: 'sg-game-detail',
  standalone: true,
  imports: [DatePipe, FormsModule, RouterLink, ImageDirective, GameplayGalleryComponent],
  templateUrl: './game-detail.component.html',
  styleUrl: './game-detail.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GameDetailComponent implements OnInit {
  private readonly gamesService = inject(GamesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  private readonly catalog = signal<Game[]>([]);
  readonly retro = this.route.snapshot.data['retro'] === true;
  readonly catalogPath = this.retro ? '/retro/games' : '/pc/games';
  readonly gameRoute = gameRoute;
  private readonly account = signal<AccountSummary | null>(null);
  readonly game = signal<Game | undefined>(undefined);
  readonly loading = signal(true);
  readonly loadError = signal(false);
  readonly message = signal('');
  readonly reviews = signal<Review[]>([]);
  readonly reviewError = signal(false);
  readonly reviewMessage = signal('');
  readonly downloading = signal(false);
  readonly downloadConfirmation = signal(false);
  readonly selectedVersion = signal<number | undefined>(undefined);
  readonly selectedPart = signal(1);
  readonly version = computed(() => this.game()?.versoes?.find(item => item.id === this.selectedVersion()));
  readonly savingReview = signal(false);
  readonly pending = signal<AccountAction | null>(null);
  readonly tab = signal<DetailTab>('about');
  readonly signedIn = signal(false);
  readonly hoverNote = signal(0);
  readonly notes = [1, 2, 3, 4, 5];
  readonly gameplayAlbum = computed(() => {
    const game = this.game();
    if (!this.retro || (game?.plataforma_slug === 'wii' && !game.capturas_retro?.length)) {
      return findGameplayAlbum(game?.titulo ?? '');
    }
    return game?.capturas_retro?.length ? {
      folder: '', source: '',
      screenshots: game.capturas_retro.map(image => ({ file: image.url, alt: image.alt, source: image.url }))
    } : undefined;
  });
  readonly reviewAverage = computed(() => {
    const reviews = this.reviews();
    return reviews.length ? reviews.reduce((total, review) => total + review.nota, 0) / reviews.length : 0;
  });
  readonly ownReview = computed(() => {
    const username = this.account()?.user.username;
    return username ? this.reviews().find(review => review.usuario_nome === username) : undefined;
  });
  readonly owned = computed(() => this.account()?.biblioteca.some(item => item.id === this.game()?.id) ?? false);
  readonly favorite = computed(() => this.account()?.favoritos.some(item => item.id === this.game()?.id) ?? false);
  readonly inCart = computed(() => this.account()?.carrinho.some(item => item.jogo.id === this.game()?.id) ?? false);
  readonly related = computed(() => {
    const current = this.game();
    if (!current) return [];
    const others = this.catalog().filter(item => item.id !== current.id);
    const matches = current.plataforma_slug
      ? others.filter(item => item.plataforma_slug === current.plataforma_slug)
      : others.filter(item => current.categoria && item.categoria === current.categoria);
    return matches.slice(0, 3);
  });
  reviewNote = 0;
  reviewComment = '';

  ngOnInit(): void {
    this.route.paramMap.pipe(
      switchMap(params => {
        const id = Number(params.get('id'));
        this.loading.set(true);
        this.game.set(undefined);
        this.reviewMessage.set('');
        this.loadError.set(false);
        this.message.set('');
        this.tab.set('about');
        this.reviewNote = 0;
        this.reviewComment = '';
        this.hoverNote.set(0);
        this.pending.set(null);
        this.savingReview.set(false);
        this.downloading.set(false);
        this.downloadConfirmation.set(false);
        const slug = params.get('slug');
        const games = this.retro ? this.gamesService.getRetroGames() : this.gamesService.getGames();
        const selection = this.retro && slug ? this.gamesService.getRetroGame(slug).pipe(
          catchError(error => error.status === 404 ? of(undefined) : of(null))
        ) : of(undefined);
        return forkJoin({
          games: games.pipe(catchError(() => of(null))),
          selection,
          account: this.hasSession() ? this.gamesService.getAccountSummary().pipe(catchError(() => of(null))) : of(null)
        }).pipe(switchMap(({ games, selection, account }) => {
          const game = this.retro ? selection : games?.find(item => slug ? item.slug_pc === slug : item.id === id);
          return forkJoin({
            games: of(games),
            related: game && this.retro && game.plataforma_slug
              ? this.gamesService.getRetroGames({ platform: game.plataforma_slug }).pipe(catchError(() => of(games)))
              : of(games),
            game: of(game), account: of(account),
            reviews: game && !game.showcase_only ? this.gamesService.getReviews(game.id).pipe(catchError(() => of(null))) : of([])
          });
        }));
      }),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe(({ games, related, game, reviews, account }) => {
      this.loadError.set(this.retro ? game === null : !games);
      this.catalog.set(related ?? games ?? []);
      this.game.set(game ?? undefined);
      this.selectedVersion.set(game?.versoes?.[0]?.id);
      this.selectedPart.set(1);
      this.reviews.set(reviews ?? []);
      this.reviewError.set(!reviews);
      this.account.set(account);
      this.signedIn.set(this.hasSession());
      const ownReview = this.ownReview();
      this.reviewNote = ownReview?.nota ?? 0;
      this.reviewComment = ownReview?.comentario ?? '';
      this.loading.set(false);
    });
  }

  readonly imageUrl = gameImageUrl;
  readonly catalogText = repairCatalogText;

  formatPrice(game: Game): string {
    return game.gratuito ? 'Grátis' : Number(game.preco).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  }

  downloadStatus(game: Game): string {
    const status = game.download_status ?? (game.download_disponivel ? 'external' : 'unavailable');
    if (status === 'verified') return 'Arquivo local presente';
    if (status === 'external') return 'Link externo; disponibilidade verificada ao iniciar o download';
    return 'Sem download pronto';
  }

  formatRating(value: Game['avaliacao']): string {
    return Number(value).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  }

  showReviews(reviewsTab: HTMLButtonElement): void {
    this.tab.set('reviews');
    reviewsTab.focus();
  }

  navigateTabs(event: KeyboardEvent, about: HTMLButtonElement, reviews: HTMLButtonElement): void {
    if (this.game()?.showcase_only) return;
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 'about' : event.key === 'End' ? 'reviews'
      : this.tab() === 'about' ? 'reviews' : 'about';
    this.tab.set(next);
    (next === 'about' ? about : reviews).focus();
  }

  downloadGame(driveConfirmed = false): void {
    const current = this.game();
    if (!current || this.downloading() || (!this.retro && !this.requireSession())) return;
    const choice = this.version();
    if (this.retro && (!current.slug_retro || !choice)) {
      this.message.set('Esta versão não está disponível para download.');
      return;
    }
    this.downloading.set(true);
    this.downloadConfirmation.set(false);
    this.message.set('');
    const request = this.retro && current.slug_retro && choice
      ? this.gamesService.preparePublicRetroDownload(current.slug_retro, {
        version: choice.id, part: this.selectedPart(),
      }, driveConfirmed)
      : this.gamesService.prepareDownload(current.id, choice
        ? { version: choice.id, part: this.selectedPart() } : undefined, driveConfirmed);
    request.subscribe({
      next: result => {
        if (this.game()?.id !== current.id) return;
        this.downloading.set(false);
        if (result.requires_confirmation) {
          this.downloadConfirmation.set(true);
          return;
        }
        try {
          const origin = API_URL || window.location.origin;
          const url = new URL(result.path, origin);
          const expectedPath = this.retro && current.slug_retro
            ? `/api/retro/games/${encodeURIComponent(current.slug_retro)}/download/arquivo/`
            : `/api/jogos/${current.id}/download/arquivo/`;
          if (url.origin !== origin || url.pathname !== expectedPath) {
            throw new Error('Link de download inválido.');
          }
          window.location.assign(url.href);
        } catch {
          this.message.set('Não foi possível iniciar o download. Tente novamente.');
        }
      },
      error: response => {
        if (this.game()?.id !== current.id) return;
        this.downloading.set(false);
        this.message.set(response.error?.detail || 'Não foi possível iniciar o download. Tente novamente.');
      },
    });
  }

  toggleFavorite(): void {
    this.runAction('favorite', id => this.gamesService.toggleFavorite(id), 'Favoritos atualizados.');
  }

  acquireGame(game: Game): void {
    if (game.gratuito) {
      this.runAction('library', id => this.gamesService.addFreeGame(id), 'Jogo adicionado à biblioteca.');
    } else {
      this.runAction('cart', id => this.gamesService.addToCart(id), 'Jogo adicionado ao carrinho.');
    }
  }

  saveReview(): void {
    const current = this.game();
    if (!current || !this.reviewNote || this.savingReview() || !this.requireSession()) return;
    this.savingReview.set(true);
    this.reviewMessage.set('');
    this.gamesService.saveReview(current.id, this.reviewNote, this.reviewComment.trim()).subscribe({
      next: review => {
        if (this.game()?.id !== current.id) return;
        this.savingReview.set(false);
        const editing = !!this.ownReview();
        this.reviews.update(items => [review, ...items.filter(item => item.id !== review.id)]);
        this.reviewComment = review.comentario;
        this.reviewMessage.set(editing ? 'Avaliação atualizada.' : 'Avaliação publicada.');
      },
      error: response => {
        if (this.game()?.id !== current.id) return;
        this.savingReview.set(false);
        this.reviewMessage.set(response.error?.detail || 'Não foi possível publicar a avaliação.');
      },
    });
  }

  private hasSession(): boolean {
    return Boolean(localStorage.getItem('spacegames_access'));
  }

  private requireSession(): boolean {
    if (this.hasSession()) return true;
    void this.router.navigate(['/login'], { queryParams: { next: this.router.url } });
    return false;
  }

  private runAction(action: AccountAction, request: (id: number) => Observable<{ account: AccountSummary }>, success: string): void {
    const current = this.game();
    if (!current || this.pending() || !this.requireSession()) return;
    this.pending.set(action);
    this.message.set('');
    request(current.id).subscribe({
      next: ({ account }) => {
        if (this.game()?.id !== current.id) return;
        this.account.set(account);
        this.pending.set(null);
        this.message.set(success);
      },
      error: response => {
        if (this.game()?.id !== current.id) return;
        this.pending.set(null);
        this.message.set(response.error?.detail || 'Não foi possível concluir a ação.');
      },
    });
  }
}
