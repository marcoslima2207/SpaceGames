import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';

// Artwork panel bounds in the four supplied 2304 × 1728 reference sheets.
const consoleSheets = [
  {
    keys: ['arcade', 'atari-2600', 'cps1', 'cps2', 'cps3', 'dreamcast', 'game-boy', 'game-boy-advance'],
    columns: [61, 620, 1177, 1735], rows: [339, 1032], width: 505, height: 488,
  },
  {
    keys: ['game-boy-color', 'game-gear', 'gamecube', 'mame', 'master-system', 'mega-drive', 'neo-geo', 'neo-geo-pocket-color'],
    columns: [60, 619, 1176, 1734], rows: [296, 1008], width: 506, height: 502,
  },
  {
    keys: ['nes', 'nintendo-3ds', 'nintendo-64', 'nintendo-ds', 'pc-engine', 'playstation-1', 'playstation-2', 'psp'],
    columns: [60, 619, 1176, 1734], rows: [308, 1014], width: 506, height: 506,
  },
  {
    keys: ['super-nintendo', 'wii', 'wonderswan'],
    columns: [47, 612, 1177], rows: [303], width: 512, height: 511,
  },
];
const referenceWidth = 2304;
const referenceHeight = 1728;

const emulators = [
  'dolphin', 'duckstation', 'finalburn neo', 'flycast', 'mame', 'melonds', 'mgba', 'mesen',
  'pcsx2', 'ppsspp', 'retroarch', 'sameboy', 'snes9x',
];

@Component({
  selector: 'sg-retro-cover',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="artwork" [style.aspect-ratio]="referenceArt()?.aspectRatio" aria-hidden="true">
      @if (src() && failedImage() !== src()) {
        <img [src]="src()" (error)="failedImage.set(src())" loading="lazy" decoding="async" alt="">
      } @else if (referenceArt(); as art) {
        <span class="reference-tile" [style.background-image]="art.image"
              [style.background-size]="art.size" [style.background-position]="art.position"></span>
      }
    </div>
  `,
  styles: [`
    :host { display: block; min-width: 0; }
    .artwork { aspect-ratio: var(--retro-cover-ratio, 1.17); position: relative; isolation: isolate; overflow: hidden; background: #18142e; }
    .reference-tile {
      position: absolute;
      inset: 0;
      background-repeat: no-repeat;
    }
    img { width: 100%; height: 100%; display: block; object-fit: contain; }
  `]
})
export class RetroCoverComponent {
  readonly coverKey = input.required<string>();
  readonly kind = input<'console' | 'emulator'>('console');
  readonly src = input<string>();
  readonly failedImage = signal<string | undefined>(undefined);

  private readonly key = computed(() => this.coverKey().trim().toLowerCase());
  readonly referenceArt = computed(() => {
    if (this.kind() === 'emulator') {
      const match = emulators.indexOf(this.key());
      const index = match === -1 ? 13 : match;
      return {
        image: 'url("assets/retro-art/emulators.webp")',
        aspectRatio: '1',
        size: '400% 400%',
        position: `${index % 4 * (100 / 3)}% ${Math.floor(index / 4) * (100 / 3)}%`,
      };
    }

    for (const [sheetIndex, sheet] of consoleSheets.entries()) {
      const index = sheet.keys.indexOf(this.key());
      if (index === -1) continue;

      const { columns, rows, width, height } = sheet;
      const x = columns[index % columns.length];
      const y = rows[Math.floor(index / columns.length)];
      return {
        image: `url("assets/retro-art/console-art-${sheetIndex + 1}.webp")`,
        aspectRatio: `${width} / ${height}`,
        size: `${referenceWidth / width * 100}% ${referenceHeight / height * 100}%`,
        position: `${x / (referenceWidth - width) * 100}% ${y / (referenceHeight - height) * 100}%`,
      };
    }
    return null;
  });
}
