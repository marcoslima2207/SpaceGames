import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe, NgTemplateOutlet, UpperCasePipe } from '@angular/common';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { SpaceSkyComponent } from './space-sky.component';
import { ImageDirective } from './image.directive';
import { gameImageUrl } from './game-image';
import { AccountSummary, Game, GamesService } from './games.service';

@Component({
  selector: 'sg-account-page',
  standalone: true,
  imports: [RouterLink, UpperCasePipe, DatePipe, DecimalPipe, NgTemplateOutlet, FormsModule, ImageDirective, SpaceSkyComponent],
  templateUrl: './account-page.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class AccountPageComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly gamesService = inject(GamesService);
  readonly mode = this.route.snapshot.data['mode'] as string;
  readonly games = signal<Game[]>([]);
  readonly account = signal<AccountSummary | undefined>(undefined);
  readonly authenticated = signal(Boolean(localStorage.getItem('spacegames_access')));
  readonly message = signal('');
  readonly checkingOut = signal(false);
  confirmSimulation = false;
  readonly title = this.mode === 'biblioteca' ? 'Minha biblioteca' : this.mode === 'favoritos' ? 'Meus favoritos' : this.mode === 'perfil' ? 'Meu perfil' : 'Seu carrinho';
  readonly description = this.mode === 'biblioteca' ? 'Tudo o que você já conquistou, em um só lugar.' : this.mode === 'favoritos' ? 'Os jogos que você quer acompanhar de perto.' : this.mode === 'perfil' ? 'Sua identidade e seu histórico no SpaceGames.' : 'Sua próxima sessão começa aqui.';

  ngOnInit(): void {
    if (!this.authenticated()) return;
    this.loadAccount();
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

  private loadAccount(): void {
    this.gamesService.getAccountSummary().subscribe({
      next: (account) => {
        this.account.set(account);
        this.games.set(this.mode === 'biblioteca' ? account.biblioteca : this.mode === 'favoritos' ? account.favoritos : this.mode === 'perfil' ? [] : account.carrinho.map((item) => item.jogo));
      },
      error: (response: { status?: number }) => {
        if (response.status === 401) this.authenticated.set(false);
        this.message.set('Não foi possível carregar sua conta. Tente novamente.');
      }
    });
  }
  imageUrl = gameImageUrl;
}
