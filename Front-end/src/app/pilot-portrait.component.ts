import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Pilot } from './games.service';

@Component({
  selector: 'sg-pilot-portrait',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: {
    'aria-hidden': 'true',
    '[style.background-image]': 'art()',
    '[style.background-position]': 'position()',
  },
  styles: [`
    :host {
      display: block;
      width: 100%;
      aspect-ratio: 1;
      background-size: 714.286% auto;
      background-repeat: no-repeat;
    }
  `],
  template: '',
})
export class PilotPortraitComponent {
  readonly pilot = input.required<Pilot>();
  readonly art = computed(() => `url("assets/pilots/pilots-${this.pilot().sheet}.jpg")`);
  readonly position = computed(() => {
    const { sheet, slot } = this.pilot();
    const x = [278, 625, 974, 1320][slot % 4];
    const y = slot < 4 ? 329 : sheet === 3 ? 659 : 664;
    const height = sheet === 3 ? 893 : 900;
    return `${100 * (x - 112) / (1600 - 224)}% ${100 * (y - 112) / (height - 224)}%`;
  });
}
