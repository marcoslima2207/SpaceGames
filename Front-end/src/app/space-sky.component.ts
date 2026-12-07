import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
  selector: 'sg-space-sky',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'orbit-sky', 'aria-hidden': 'true' },
  template: `
    <span class="orbit-cloud cloud-left"></span>
    <span class="orbit-cloud cloud-center"></span>
    <span class="orbit-cloud cloud-right"></span>
    <span class="orbit-constellation"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></span>
  `
})
export class SpaceSkyComponent {}
