import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { SpaceSkyComponent } from './space-sky.component';

const COVERS = {
  explore: ['images_halo1.jfif', 'foto_capa_sonic.png', 'images_9.jpg', 'rayman-legends.jpg', 'balatro.jpg', 'dead-cells.jpg'],
  library: ['images_halo_2.jfif', 'images_3.jpg', 'final-fantasy-v.jpg', 'undertale.png', 'resident-evil-2.jpg', 'dark-souls.jpg'],
  favorites: ['foto_capa_sonic.png', 'balatro.jpg', 'undertale.png', 'images_6.jpg', 'dead-cells.jpg', 'rayman-legends.jpg'],
  cart: ['images_8.jpg', 'resident-evil-2.jpg', 'dark-souls.jpg', 'outlast.jpg', 'images_9.jpg', 'crazy-taxi.jpg'],
};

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
    @for (cover of covers(); track cover) {
      <img class="game-backdrop-cover" [src]="'assets/backdrop-covers/' + cover" alt="" decoding="async">
    }
  `
})
export class GameBackdropComponent {
  readonly scene = input.required<GameBackdropScene>();
  readonly covers = computed(() => COVERS[this.scene()]);
}
