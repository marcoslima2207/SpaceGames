import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { combineLatest, forkJoin, of, switchMap, catchError } from 'rxjs';
import { Emulator, Game, GamesService, Platform, gameRoute } from '../../games.service';
import { ImageDirective } from '../../image.directive';
import { gameImageUrl } from '../../game-image';
import { RetroCoverComponent } from './retro-cover.component';

@Component({
  standalone: true,
  imports: [FormsModule, RouterLink, ImageDirective, RetroCoverComponent],
  templateUrl: './retro-catalog.component.html',
  styleUrl: './retro-catalog.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class RetroCatalogComponent implements OnInit {
  private readonly service = inject(GamesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroy = inject(DestroyRef);
  readonly mode = this.route.snapshot.data['mode'] as string;
  readonly games = signal<Game[]>([]);
  readonly platforms = signal<Platform[]>([]);
  readonly categories = signal<{ nome: string; slug: string }[]>([]);
  readonly emulators = signal<Emulator[]>([]);
  readonly popular = signal<Game[]>([]);
  readonly loading = signal(true);
  readonly error = signal(false);
  readonly page = signal(1);
  readonly total = signal(0);
  readonly localPreview = signal(false);
  readonly showcase = signal(false);
  readonly localDownloads = signal(false);
  readonly slug = signal('');
  readonly platform = computed(() => this.platforms().find(platform => platform.slug === this.slug()));
  readonly featured = computed(() => this.games().filter(game => game.destaque).slice(0, 4));
  readonly imageUrl = gameImageUrl;
  readonly gameRoute = gameRoute;
  query = '';
  console = '';
  sort = '';
  category = '';
  region = '';

  ngOnInit(): void {
    combineLatest([this.route.paramMap, this.route.queryParamMap]).pipe(
      switchMap(([params, query]) => {
        this.loading.set(true);
        this.error.set(false);
        const slug = params.get('slug') || '';
        this.slug.set(slug);
        this.query = query.get('q') || '';
        this.sort = query.get('sort') || '';
        this.category = query.get('category') || '';
        this.region = query.get('region') || '';
        this.page.set(Math.max(1, Number(query.get('page')) || 1));
        this.console = slug || query.get('platform') || '';
        const isEmulators = this.mode === 'emulators';
        return forkJoin({
          platforms: this.service.getPlatforms(),
          games: isEmulators || this.mode === 'consoles'
            ? of({ count: 0, results: [], preview: false, preview_downloads: false, showcase: false }) : this.service.getRetroPage({
            q: this.query, platform: this.console, sort: this.sort, category: this.category, region: this.region,
            page: String(this.page())
          }),
          categories: this.mode === 'games' || this.mode === 'platform' || this.mode === 'home'
            ? this.service.getRetroCategories() : of([]),
          popular: this.mode === 'home' ? this.service.getRetroGames({ sort: 'popular' }) : of([]),
          emulators: isEmulators ? this.service.getEmulators(this.console) : of([])
        }).pipe(catchError(() => of(null)));
      }),
      takeUntilDestroyed(this.destroy)
    ).subscribe(data => {
      this.loading.set(false);
      this.error.set(!data);
      this.platforms.set(data?.platforms ?? []);
      this.games.set(data?.games.results ?? []);
      this.total.set(data?.games.count ?? 0);
      this.localPreview.set(data?.games.preview === true);
      this.showcase.set(data?.games.showcase === true);
      this.localDownloads.set(data?.games.preview_downloads === true);
      this.popular.set(data?.popular ?? []);
      this.categories.set(data?.categories ?? []);
      this.emulators.set(data?.emulators ?? []);
    });
  }

  search(page = 1): void {
    void this.router.navigate(['/retro/games'], {
      queryParams: { q: this.query.trim() || null, platform: this.console || null, sort: this.sort || null,
        category: this.category || null, region: this.region.trim() || null, page: page === 1 ? null : page }
    });
  }
}
