import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { Pilot } from './games.service';

@Component({
  selector: 'sg-pilot-portrait',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true' },
  styleUrl: './pilot-portrait.component.css',
  template: `
    <span class="portrait-art" [style.background-image]="art()" [style.background-position]="position()"
      [style.--float-delay]="floatDelay()" [style.--float-duration]="floatDuration()"></span>
  `,
})
export class PilotPortraitComponent {
  readonly pilot = input.required<Pilot>();
  readonly floatDelay = computed(() => `-${(this.pilot().sheet * 0.47 + this.pilot().slot * 0.83).toFixed(2)}s`);
  readonly floatDuration = computed(() => `${(5.4 + (this.pilot().slot % 4) * 0.35).toFixed(2)}s`);
  readonly art = computed(() => `url("assets/pilots/pilots-${this.pilot().sheet}.jpg")`);
  readonly position = computed(() => {
    const { sheet, slot } = this.pilot();
    const x = [278, 625, 974, 1320][slot % 4];
    const height = sheet <= 2 ? 900 : 893;
    const y = slot < 4 ? 329 : height === 900 ? 664 : 659;
    return `${100 * (x - 112) / (1600 - 224)}% ${100 * (y - 112) / (height - 224)}%`;
  });
}
