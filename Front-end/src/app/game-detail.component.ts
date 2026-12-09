import { Observable } from 'rxjs';
import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Game, GamesService, Review } from './games.service';
import { API_URL } from './api.config';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';

@Component({
  selector: 'sg-game-detail',
  standalone: true,
  imports: [FormsModule, RouterLink, ImageDirective],
  templateUrl: './game-detail.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class GameDetailComponent implements OnInit {
  private readonly gamesService = inject(GamesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  readonly game = signal<Game | undefined>(undefined);
  readonly loading = signal(true);
  readonly message = signal('');
  readonly reviews = signal<Review[]>([]);
  readonly downloading = signal(false);
  reviewNote = 5;
  reviewComment = '';

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.gamesService.getGames().subscribe((games) => { this.game.set(games.find((item) => item.id === id)); this.loading.set(false); });
    this.gamesService.getReviews(id).subscribe((reviews) => this.reviews.set(reviews));
  }
  imageUrl = gameImageUrl;
  formatPrice(game: Game): string { return game.gratuito ? 'GRÁTIS' : Number(game.preco).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }); }
  downloadGame(): void {
    const current = this.game();
    if (!current || this.downloading()) return;
    if (!localStorage.getItem('spacegames_access')) {
      void this.router.navigateByUrl('/login');
      return;
    }
    this.downloading.set(true);
    this.message.set('');
    this.gamesService.prepareDownload(current.id).subscribe({
      next: ({ path }) => {
        this.downloading.set(false);
        const origin = API_URL || window.location.origin;
        const url = new URL(path, origin);
        if (url.origin !== origin || url.pathname !== '/api/jogos/' + current.id + '/download/arquivo/') {
          this.message.set('Não foi possível iniciar o download. Tente novamente.');
          return;
        }
        window.location.assign(url.href);
      },
      error: response => {
        this.downloading.set(false);
        this.message.set(response.error?.detail || 'Não foi possível iniciar o download. Tente novamente.');
      }
    });
  }

  toggleFavorite(): void { this.runAction((id) => this.gamesService.toggleFavorite(id), 'Favorito atualizado.'); }
  addToCart(): void { this.runAction((id) => this.gamesService.addToCart(id), 'Jogo adicionado ao carrinho.'); }
  addFreeGame(): void { this.runAction((id) => this.gamesService.addFreeGame(id), 'Jogo adicionado à biblioteca.'); }
  saveReview(): void {
    const current = this.game();
    if (!current) return;
    if (!localStorage.getItem('spacegames_access')) { this.router.navigateByUrl('/login'); return; }
    this.gamesService.saveReview(current.id, this.reviewNote, this.reviewComment).subscribe({
      next: (review) => { this.reviews.update((items) => [review, ...items.filter((item) => item.usuario_nome !== review.usuario_nome)]); this.message.set('Avaliação publicada.'); },
      error: (response: { error?: { detail?: string } }) => this.message.set(response.error?.detail || 'Não foi possível publicar a avaliação.')
    });
  }

  private runAction(action: (id: number) => Observable<unknown>, success: string): void {
    const current = this.game();
    if (!current) return;
    if (!localStorage.getItem('spacegames_access')) { this.router.navigateByUrl('/login'); return; }
    action(current.id).subscribe({ next: () => this.message.set(success), error: (response: { error?: { detail?: string } }) => this.message.set(response.error?.detail || 'Não foi possível concluir a ação.') });
  }
}
