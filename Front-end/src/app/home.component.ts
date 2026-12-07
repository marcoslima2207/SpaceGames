import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Game, GamesService } from './games.service';
import { SpaceSkyComponent } from './space-sky.component';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';

@Component({
  selector: 'sg-home',
  standalone: true,
  imports: [FormsModule, RouterLink, ImageDirective, SpaceSkyComponent],
  templateUrl: './home.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class HomeComponent implements OnInit {
  private readonly gamesService = inject(GamesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  readonly xp = signal(Number(localStorage.getItem('spacegames_xp') || 740));
  readonly level = computed(() => Math.floor(this.xp() / 1000) + 1);
  readonly levelProgress = computed(() => this.xp() % 1000 / 10);
  readonly username = signal('Visitante');
  readonly favoriteIds = signal<number[]>([]);
  readonly pendingFavorites = signal<number[]>([]);
  readonly favoriteMessage = signal('');
  readonly games = signal<Game[]>([]);
  readonly loading = signal(true);
  readonly error = signal(false);
  readonly query = signal('');
  readonly freeOnly = signal(false);
  readonly category = signal<number | 'all'>('all');
  readonly missionComplete = signal(localStorage.getItem('spacegames_mission') === 'complete');
  readonly sessionGames = computed(() => {
    const games = this.games();
    const titles = ['halo: combat evolved', 'halo 2', 'sonic the hedgehog', 'manhunt'];
    const selected = titles.flatMap(title => {
      const game = games.find(item => item.titulo.toLowerCase() === title)
        ?? games.find(item => item.titulo.toLowerCase().startsWith(title));
      return game ? [game] : [];
    });
    return [...new Set([...selected, ...games])].slice(0, 4);
  });
  readonly spotlight = computed(() => this.sessionGames()[0]);
  readonly freeGames = computed(() => this.games().filter((game) => game.gratuito));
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

  ngOnInit(): void {
    if (localStorage.getItem('spacegames_access')) {
      this.gamesService.getAccountSummary().subscribe({
        next: account => {
          this.username.set(account.user.first_name || account.user.username);
          this.favoriteIds.set(account.favoritos.map(game => game.id));
        },
        error: () => this.username.set('Visitante')
      });
    }
    this.route.queryParamMap.subscribe((params) => this.query.set(params.get('q') || ''));
    this.gamesService.getGames().subscribe({
      next: (games) => { this.games.set(games); this.loading.set(false); },
      error: () => { this.loading.set(false); this.error.set(true); }
    });
  }
  clearFilters(): void {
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

  showFreeGames(): void {
    this.query.set('');
    this.category.set('all');
    this.freeOnly.set(true);
  }

  selectCategory(category: number | 'all'): void { this.category.set(category); }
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

  completeMission(): void {
    if (this.missionComplete()) return;
    this.missionComplete.set(true);
    this.xp.update(value => value + 120);
    localStorage.setItem('spacegames_mission', 'complete');
    localStorage.setItem('spacegames_xp', String(this.xp()));
  }
}
