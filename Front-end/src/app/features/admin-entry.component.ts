import { ChangeDetectionStrategy, Component } from '@angular/core';
import { API_URL } from '../api.config';

@Component({
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="account-page">
      <h1>Administração SpaceGames</h1>
      <p>Gerencie os catálogos, arquivos e licenças usando uma conta com permissão administrativa.</p>
      <a class="primary-button" [href]="adminUrl">Abrir painel Django</a>
      <a class="secondary-button" [href]="adminUrl + 'games/importacaoretro/'">Importação do Google Drive</a>
    </section>
  `
})
export class AdminEntryComponent {
  readonly adminUrl = `${API_URL}/admin/`;
}
