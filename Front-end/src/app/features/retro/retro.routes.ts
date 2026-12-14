import { Routes } from '@angular/router';
import { AccountPageComponent } from '../../account-page.component';
import { GameDetailComponent } from '../../game-detail.component';
import { RetroCatalogComponent } from './retro-catalog.component';

export const retroRoutes: Routes = [
  { path: '', pathMatch: 'full', component: RetroCatalogComponent, data: { mode: 'home' } },
  { path: 'games', component: RetroCatalogComponent, data: { mode: 'games' } },
  { path: 'consoles', component: RetroCatalogComponent, data: { mode: 'consoles' } },
  { path: 'platform/:slug', component: RetroCatalogComponent, data: { mode: 'platform' } },
  { path: 'game/:slug', component: GameDetailComponent, data: { retro: true } },
  { path: 'emulators', component: RetroCatalogComponent, data: { mode: 'emulators' } },
  { path: 'favorites', component: AccountPageComponent, data: { mode: 'perfil', tab: 'favorites', area: 'retro' } },
  { path: 'downloads', component: AccountPageComponent, data: { mode: 'perfil', tab: 'downloads', area: 'retro' } },
];
