import { ChangeDetectionStrategy, Component, HostListener, OnInit, computed, effect, inject, signal } from '@angular/core';
import { finalize } from 'rxjs';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Game, GamesService, Pilot, PlayerProgress } from './games.service';
import { PilotPortraitComponent } from './pilot-portrait.component';
import { GameBackdropComponent } from './game-backdrop.component';
import { ProfileMenuComponent } from './profile-menu.component';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';

// Some legacy catalog entries contain UTF-8 read as code page 850.
const LEGACY_CATALOG_CHARACTERS = new Map<string, string>([
  ["├Ç", "À"], ["├ü", "Á"], ["├é", "Â"], ["├â", "Ã"],
  ["├ë", "É"], ["├è", "Ê"], ["├ì", "Í"], ["├ô", "Ó"],
  ["├ö", "Ô"], ["├ò", "Õ"], ["├Ü", "Ú"], ["├ç", "Ç"],
  ["├á", "à"], ["├í", "á"], ["├ó", "â"], ["├ú", "ã"],
  ["├®", "é"], ["├¬", "ê"], ["├¡", "í"], ["├│", "ó"],
  ["├┤", "ô"], ["├Á", "õ"], ["├║", "ú"], ["├º", "ç"],
  ["ÔÇö", "—"], ["ÔÇô", "–"], ["ÔÇÖ", "’"],
]);
const LEGACY_CATALOG_SEQUENCE = new RegExp(Array.from(LEGACY_CATALOG_CHARACTERS.keys()).join('|'), 'g');

function repairCatalogText(text: string): string {
  return text.replace(LEGACY_CATALOG_SEQUENCE, sequence => LEGACY_CATALOG_CHARACTERS.get(sequence) ?? sequence);
}

@Component({
  selector: 'sg-home',
  standalone: true,
  imports: [FormsModule, RouterLink, ImageDirective, ProfileMenuComponent, NgTemplateOutlet, PilotPortraitComponent, GameBackdropComponent],
  templateUrl: './home.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class HomeComponent implements OnInit {
  private readonly gamesService = inject(GamesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  readonly progress = signal<PlayerProgress | undefined>(undefined);
  readonly pilot = signal<Pilot | null>(null);
  readonly claimingMission = signal(false);
  readonly missionError = signal('');
  readonly username = signal('Visitante');
  readonly avatarUrl = signal<string | null>(null);
  readonly favoriteIds = signal<number[]>([]);
  readonly pendingFavorites = signal<number[]>([]);
  readonly favoriteMessage = signal('');
  readonly games = signal<Game[]>([]);
  readonly loading = signal(true);
  readonly error = signal(false);
  readonly query = signal('');
  readonly freeOnly = signal(false);
  readonly category = signal<number | 'all'>('all');
  readonly featuredGames = computed(() => {
    const games = this.games();
    const titles = ['halo: combat evolved', 'halo 2', 'sonic the hedgehog', 'manhunt'];
    const selected = titles.flatMap(title => {
      const game = games.find(item => item.titulo.toLowerCase() === title)
        ?? games.find(item => item.titulo.toLowerCase().startsWith(title));
      return game ? [game] : [];
    });
    return [...new Set([...selected, ...games])].slice(0, 4);
  });
  readonly spotlight = computed(() => this.featuredGames()[0]);
  readonly featuredIndex = signal(0);
  readonly featuredGame = computed(() => this.featuredGames()[this.featuredIndex()] ?? this.spotlight());
  readonly pointerOnFeatured = signal(false);
  readonly focusOnFeatured = signal(false);
  readonly autoplayFeatured = signal(!window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  private readonly pageVisible = signal(!document.hidden);

  constructor() {
    effect(onCleanup => {
      if (!this.autoplayFeatured() || this.pointerOnFeatured() || this.focusOnFeatured()
        || !this.pageVisible() || this.featuredGames().length < 2) return;
      this.featuredIndex();
      const timer = window.setTimeout(() => this.stepFeatured(1), 5000);
      onCleanup(() => window.clearTimeout(timer));
    });
  }

  @HostListener('document:visibilitychange')
  updateVisibility(): void {
    this.pageVisible.set(!document.hidden);
  }

  leaveFeaturedFocus(event: FocusEvent): void {
    const previousArea = event.currentTarget as HTMLElement;
    const next = event.relatedTarget;
    this.focusOnFeatured.set(next instanceof Node && previousArea.contains(next));
  }

  stepFeatured(direction: number): void {
    const count = this.featuredGames().length;
    if (count < 2) return;
    this.featuredIndex.update(index => (index + direction + count) % count);
  }

  readonly categories = computed(() => {
    const seen = new Map<number, string>();
    this.games().forEach((game) => { if (game.categoria && game.categoria_nome) seen.set(game.categoria, game.categoria_nome); });
    return Array.from(seen, ([id, name]) => ({ id, name }));
  });
  readonly filteredGames = computed(() => {
    const search = this.query().trim().toLocaleLowerCase();
    return this.games().filter((game) => {
      const matchesCategory = this.category() === 'all' || game.categoria === this.category();
      const searchable = `${game.titulo} ${game.descricao} ${game.desenvolvedor ?? ''}`.toLocaleLowerCase();
      const matchesPrice = !this.freeOnly() || game.gratuito;
      return matchesCategory && matchesPrice && (!search || searchable.includes(search));
    });
  });

  readonly page = signal(1);
  readonly order = signal<'featured' | 'rating' | 'title'>('featured');
  readonly pageSize = 8;
  readonly sortedGames = computed(() => {
    const games = [...this.filteredGames()];
    const order = this.order();
    if (order === 'title') return games.sort((a, b) => a.titulo.localeCompare(b.titulo, 'pt-BR'));
    if (order === 'rating') return games.sort((a, b) => Number(b.avaliacao ?? 0) - Number(a.avaliacao ?? 0));
    const front = this.featuredGames().filter(game => game !== this.spotlight());
    return [...front.filter(game => games.includes(game)), ...games.filter(game => !front.includes(game))];
  });
  readonly pages = computed(() => Array.from({ length: Math.ceil(this.sortedGames().length / this.pageSize) }, (_, index) => index + 1));
  readonly pageGames = computed(() => this.sortedGames().slice((this.page() - 1) * this.pageSize, this.page() * this.pageSize));

  ngOnInit(): void {
    if (localStorage.getItem('spacegames_access')) {
      this.gamesService.getAccountSummary().subscribe({
        next: account => {
          this.username.set(account.user.first_name || account.user.username);
          this.avatarUrl.set(account.user.avatar_url ?? null);
          this.pilot.set(account.user.pilot ?? null);
          this.progress.set(account.progress);
          this.favoriteIds.set(account.favoritos.map(game => game.id));
        },
        error: () => this.username.set('Visitante')
      });
    }
    this.route.queryParamMap.subscribe(params => {
      this.query.set(params.get('q') || '');
      this.page.set(1);
    });
    this.gamesService.getGames().subscribe({
      next: games => {
        this.games.set(games.map(game => ({
          ...game,
          descricao: repairCatalogText(game.descricao),
          categoria_nome: game.categoria_nome ? repairCatalogText(game.categoria_nome) : game.categoria_nome,
        })));
        this.loading.set(false);
      },
      error: () => { this.loading.set(false); this.error.set(true); }
    });
  }
  claimMission(): void {
    if (this.claimingMission() || this.progress()?.mission_complete) return;
    this.missionError.set('');
    this.claimingMission.set(true);
    this.gamesService.claimDailyMission().pipe(
      finalize(() => this.claimingMission.set(false))
    ).subscribe({
      next: progress => this.progress.set(progress),
      error: () => this.missionError.set('Não foi possível resgatar o XP. Tente novamente.'),
    });
  }

  clearFilters(): void {
    this.page.set(1);
    this.query.set('');
    this.category.set('all');
    this.freeOnly.set(false);
    if (this.route.snapshot.queryParamMap.has('q')) {
      void this.router.navigate([], {
        relativeTo: this.route,
        queryParams: { q: null },
        queryParamsHandling: 'merge',
        preserveFragment: true,
        replaceUrl: true
      });
    }
  }

  selectCategory(category: number | 'all'): void {
    this.category.set(category);
    this.page.set(1);
  }
  imageUrl = gameImageUrl;
  formatPrice(game: Game): string { return game.gratuito ? 'Grátis' : Number(game.preco).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }); }
  toggleFavorite(game: Game): void {
    if (!localStorage.getItem('spacegames_access')) {
      void this.router.navigateByUrl('/login');
      return;
    }
    if (this.pendingFavorites().includes(game.id)) return;
    this.favoriteMessage.set('');
    this.pendingFavorites.update(ids => [...ids, game.id]);
    this.gamesService.toggleFavorite(game.id).subscribe({
      next: ({ account }) => {
        this.progress.set(account.progress);
        const saved = account.favoritos.some(item => item.id === game.id);
        this.favoriteIds.update(ids => saved
          ? [...new Set([...ids, game.id])]
          : ids.filter(id => id !== game.id));
        this.pendingFavorites.update(ids => ids.filter(id => id !== game.id));
      },
      error: () => {
        this.pendingFavorites.update(ids => ids.filter(id => id !== game.id));
        this.favoriteMessage.set('Não foi possível atualizar o favorito. Tente novamente.');
      }
    });
  }
}
