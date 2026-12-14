import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, computed, inject, input, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { Observable, Subscription } from 'rxjs';
import { Game, DownloadEntry, GamesService, Platform, gameRoute } from './games.service';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';

@Component({
  selector: 'sg-profile-collection',
  standalone: true,
  imports: [FormsModule, DatePipe, RouterLink, ImageDirective],
  templateUrl: './profile-collection.component.html',
  styleUrl: './profile-collection.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ProfileCollectionComponent implements OnInit {
  private readonly service = inject(GamesService);
  private readonly destroy = inject(DestroyRef);
  private request?: Subscription;
  readonly mode = input.required<'pc' | 'retro' | 'favorites' | 'downloads'>();
  readonly library = input.required<Game[]>();
  readonly fixedArea = input<'pc' | 'retro'>();
  readonly platforms = signal<Platform[]>([]);
  readonly favorites = signal<Game[]>([]);
  readonly downloads = signal<DownloadEntry[]>([]);
  readonly total = signal(0);
  readonly page = signal(1);
  readonly loading = signal(false);
  readonly error = signal(false);
  readonly visibleGames = computed(() => this.mode() === 'favorites' ? this.favorites()
    : this.library().filter(game => !!game.plataforma_slug === (this.mode() === 'retro')));
  readonly imageUrl = gameImageUrl;
  readonly gameRoute = gameRoute;
  area = '';
  platform = '';
  date = '';

  ngOnInit(): void {
    if (!['favorites', 'downloads'].includes(this.mode())) return;
    this.area = this.fixedArea() || '';
    this.service.getPlatforms().pipe(takeUntilDestroyed(this.destroy)).subscribe({
      next: platforms => this.platforms.set(platforms),
      error: () => {}
    });
    this.load();
  }

  load(page = 1): void {
    this.request?.unsubscribe();
    this.error.set(false);
    this.loading.set(true);
    this.page.set(page);
    const filters = { area: this.area, platform: this.area === 'pc' ? '' : this.platform, date: this.date };
    const result: Observable<Game[] | { count: number; results: DownloadEntry[] }> =
      this.mode() === 'downloads' ? this.service.getDownloads(filters, page) : this.service.getFavorites(filters);
    this.request = result.pipe(takeUntilDestroyed(this.destroy)).subscribe({
      next: data => {
        if (Array.isArray(data)) this.favorites.set(data);
        else {
          this.downloads.set(data.results);
          this.total.set(data.count);
        }
        this.loading.set(false);
      },
      error: () => {
        this.error.set(true);
        this.loading.set(false);
      }
    });
  }
}
