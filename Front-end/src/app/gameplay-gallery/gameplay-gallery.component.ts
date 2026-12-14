import {
  ChangeDetectionStrategy, Component, computed, ElementRef, input, signal, viewChild
} from '@angular/core';
import { GameplayAlbum } from './gameplay-catalog';

@Component({
  selector: 'sg-gameplay-gallery',
  templateUrl: './gameplay-gallery.component.html',
  styleUrl: './gameplay-gallery.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class GameplayGalleryComponent {
  readonly title = input.required<string>();
  readonly album = input<GameplayAlbum>();
  readonly screenshots = computed(() => this.album()?.screenshots ?? []);
  readonly current = computed(() => this.screenshots()[this.index()]);
  readonly index = signal(0);
  readonly loaded = signal(new Set<string>());
  readonly failed = signal(new Set<string>());
  private readonly viewer = viewChild<ElementRef<HTMLDialogElement>>('viewer');
  private readonly thumbnails = viewChild<ElementRef<HTMLElement>>('thumbnails');
  private touchOrigin?: { x: number; y: number };
  private swiped = false;

  imageUrl(file: string): string {
    if (file.startsWith('https://')) return file;
    return `assets/gameplay/${this.album()?.folder}/${file}`;
  }

  recordLoad(file: string, loaded: boolean): void {
    (loaded ? this.loaded : this.failed).update((files) => new Set(files).add(file));
  }

  select(index: number): void {
    this.index.set(index);
    const strip = this.thumbnails()?.nativeElement;
    const thumb = strip?.children.item(index);
    if (strip && thumb) {
      const stripBounds = strip.getBoundingClientRect();
      const thumbBounds = thumb.getBoundingClientRect();
      if (thumbBounds.left < stripBounds.left) strip.scrollBy({ left: thumbBounds.left - stripBounds.left });
      if (thumbBounds.right > stripBounds.right) strip.scrollBy({ left: thumbBounds.right - stripBounds.right });
    }
  }

  step(delta: number): void {
    const count = this.screenshots().length;
    if (count > 1) this.select((this.index() + delta + count) % count);
  }

  useKeyboard(event: KeyboardEvent): void {
    const last = this.screenshots().length - 1;
    if (last < 1 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    switch (event.key) {
      case 'ArrowLeft': this.step(-1); break;
      case 'ArrowRight': this.step(1); break;
      case 'Home': this.select(0); break;
      case 'End': this.select(last); break;
      default: return;
    }
    event.preventDefault();
  }

  beginSwipe(event: TouchEvent): void {
    this.swiped = false;
    const touch = event.touches.length === 1 ? event.touches[0] : undefined;
    this.touchOrigin = touch && { x: touch.clientX, y: touch.clientY };
  }

  cancelSwipe(): void {
    this.touchOrigin = undefined;
  }

  endSwipe(event: TouchEvent): void {
    const origin = this.touchOrigin;
    this.cancelSwipe();
    if (!origin || event.touches.length) return;
    const touch = event.changedTouches[0];
    if (!touch) return;
    const x = touch.clientX - origin.x;
    const y = touch.clientY - origin.y;
    if (Math.abs(x) > 45 && Math.abs(x) > Math.abs(y)) {
      this.swiped = true;
      this.step(x < 0 ? 1 : -1);
    }
  }

  openViewer(event: MouseEvent): void {
    // Touch gestures may be followed by a synthetic click.
    if (!this.swiped || event.detail === 0) this.viewer()?.nativeElement.showModal();
    this.swiped = false;
  }
}
