import { Observable } from 'rxjs';
import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Game, GamesService, Review } from './games.service';
import { HttpResponse } from '@angular/common/http';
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
    this.gamesService.downloadGame(current.id).subscribe({
      next: (response) => { void this.openDownload(response, current.titulo); },
      error: () => {
        this.downloading.set(false);
        this.message.set('Adicione o jogo à sua biblioteca e confira se o download está disponível.');
      }
    });
  }

  private async openDownload(response: HttpResponse<Blob>, title: string): Promise<void> {
    try {
      if (!response.body) throw new Error('Download vazio.');
      if (response.headers.get('Content-Type')?.includes('application/json')) {
        const download = JSON.parse(await response.body.text()) as { url: string };
        const url = new URL(download.url);
        if (!['https:', 'http:'].includes(url.protocol)) throw new Error('Link inválido.');
        window.location.assign(url.href);
      } else {
        const disposition = response.headers.get('Content-Disposition') || '';
        const encoded = disposition.match(/filename\*=utf-8''([^;]+)/i);
        const filename = encoded ? decodeURIComponent(encoded[1])
          : disposition.match(/filename="([^"]+)"/)?.[1] || title;
        const url = URL.createObjectURL(response.body);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = filename;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    } catch {
      this.message.set('Não foi possível abrir este download. Tente novamente.');
    } finally {
      this.downloading.set(false);
    }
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
