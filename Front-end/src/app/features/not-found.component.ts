import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  standalone: true,
  imports: [RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section>
      <h1>Página não encontrada</h1>
      <p>Confira o endereço ou volte para o início do SpaceGames.</p>
      <a routerLink="/">Voltar ao início</a>
    </section>
  `,
  styles: [`
    section { max-width: 64rem; margin: auto; padding: clamp(2rem, 7vw, 6rem) 1.25rem; }
    a { color: inherit; text-underline-offset: .2em; }
  `],
})
export class NotFoundComponent {}
