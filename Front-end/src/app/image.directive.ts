import { Directive, ElementRef, HostListener, inject } from '@angular/core';

@Directive({ selector: 'img[sgImage]', standalone: true })
export class ImageDirective {
  private readonly image = inject<ElementRef<HTMLImageElement>>(ElementRef).nativeElement;

  @HostListener('error')
  onError(): void {
    const fallback = new URL('assets/default_game.svg', document.baseURI).href;
    if (this.image.src !== fallback) this.image.src = fallback;
  }
}
