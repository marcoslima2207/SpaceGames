import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { SpaceSkyComponent } from './space-sky.component';

interface CoverRails {
  left: readonly string[];
  right: readonly string[];
}

const COVERS = {
  explore: {
    dark: {
      left: ['mario-3', 'banjo-kazooie', 'metal-gear-solid', 'earthbound'],
      right: ['gta-vice-city', 'pokemon-yellow', 'tony-hawk-2', 'diablo-ii', 'super-metroid'],
    },
    light: {
      left: ['yoshis-island', 'duke-nukem-3d', 'pokemon-silver', 'sonic-adventure'],
      right: ['zelda-wind-waker', 'crash-team-racing', 'resident-evil-4', 'goldeneye-007', 'burnout-3'],
    },
  },
  library: {
    dark: {
      left: ['doom', 'sonic-1', 'super-mario-world', 'street-fighter-ii'],
      right: ['gta-san-andreas', 'pac-man', 'tetris', 'crash-bandicoot', 'half-life'],
    },
    light: {
      left: ['zelda-ocarina-of-time', 'pokemon-firered', 'mega-man-x', 'metal-gear-solid', 'chrono-trigger'],
      right: ['age-of-empires-ii', 'resident-evil-2', 'tony-hawk-2', 'need-for-speed-underground', 'diablo-ii'],
    },
  },
  favorites: {
    dark: {
      left: ['super-mario-64', 'sonic-2', 'zelda-link-to-the-past', 'doom'],
      right: ['pokemon-gold', 'pac-man', 'spyro', 'castlevania-sotn', 'space-invaders'],
    },
    light: {
      left: ['super-metroid', 'metal-slug', 'banjo-kazooie', 'contra'],
      right: ['silent-hill', 'pokemon-blue', 'mega-man-2', 'goldeneye-007', 'final-fantasy-vi'],
    },
  },
  cart: {
    dark: {
      left: ['star-fox-64', 'victorious-boxers', 'pokemon-emerald', 'gta-iii'],
      right: ['resident-evil-3', 'half-life-2', 'paper-mario', 'max-payne', 'silent-hill-2'],
    },
    light: {
      left: ['super-mario-kart', 'zelda-majoras-mask', 'street-fighter-alpha-3', 'metroid-prime'],
      right: ['final-fantasy-ix', 'pokemon-crystal', 'kingdom-hearts', 'star-wars-kotor', 'gran-turismo-2'],
    },
  },
} satisfies Record<string, { dark: CoverRails; light: CoverRails }>;

export type GameBackdropScene = keyof typeof COVERS;

@Component({
  selector: 'sg-game-backdrop',
  standalone: true,
  imports: [SpaceSkyComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'game-backdrop', 'aria-hidden': 'true' },
  template: `
    <img class="game-backdrop-sky game-backdrop-dark" src="assets/game-backdrop/sky-dark.webp" width="1600" height="900" alt="">
    <img class="game-backdrop-sky game-backdrop-light" src="assets/game-backdrop/sky-light.webp" width="1600" height="900" alt="">
    <sg-space-sky />
    @for (theme of themes; track theme) {
      <div [class]="'game-backdrop-' + theme">
        @for (side of sides; track side) {
          <div [class]="'game-backdrop-rail game-backdrop-rail-' + side">
            @for (cover of covers()[theme][side]; track cover) {
              <img class="game-backdrop-cover" [src]="'assets/backdrop-covers/' + cover + '.webp'"
                alt="" decoding="async" loading="lazy">
            }
          </div>
        }
      </div>
    }
  `
})
export class GameBackdropComponent {
  readonly scene = input.required<GameBackdropScene>();
  readonly covers = computed(() => COVERS[this.scene()]);
  readonly themes = ['dark', 'light'] as const;
  readonly sides = ['left', 'right'] as const;
}
