import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  standalone: true,
  imports: [RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="portal">
      <h1>Escolha sua próxima aventura</h1>
      <div class="worlds">
        <a class="world pc" routerLink="/pc">
          <h2>SpaceGames PC</h2>
          <p>Jogos modernos, independentes e clássicos para computador.</p>
          <span>Explorar PC <span aria-hidden="true">→</span></span>
        </a>
        <a class="world retro" routerLink="/retro">
          <h2>SpaceGames Retro</h2>
          <p>Explore consoles, jogos retrô e a central de emuladores.</p>
          <span>Explorar Retro <span aria-hidden="true">→</span></span>
        </a>
      </div>
    </section>
  `,
  styles: [`
    .portal { max-width: 76rem; margin: auto; padding: clamp(2rem, 7vw, 6rem) 1.25rem; }
    h1 { font-size: clamp(2.2rem, 5vw, 4rem); margin: 0 0 2rem; }
    .worlds { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: 1rem; }
    .world { border: 1px solid #b198ff; border-radius: 1rem; padding: clamp(1.6rem, 4vw, 3.6rem); color: white; text-decoration: none; min-height: 18rem; display: grid; align-content: end; transition: transform 160ms ease; }
    .world:hover, .world:focus-visible { transform: translateY(-.25rem); }
    .pc { background: radial-gradient(ellipse at 75% 5%, #6247a2, transparent 62%), #151638; }
    .retro { background: repeating-linear-gradient(0deg, transparent 0 4px, #0002 4px 6px), radial-gradient(ellipse at 75% 5%, #12615e, transparent 58%), #27163f; border-color: #71d8c7; }
    .world > span { font-weight: 700; margin-top: 1rem; }
    .world:hover > span, .world:focus-visible > span { text-decoration: underline; }
    @media (prefers-reduced-motion: reduce) { .world { transition: none; } }
  `]
})
export class PortalComponent {}
