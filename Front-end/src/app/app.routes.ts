import { Routes } from '@angular/router';
import { AccountPageComponent } from './account-page.component';
import { AuthPageComponent } from './auth-page.component';
import { GameDetailComponent } from './game-detail.component';
import { HomeComponent } from './home.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', loadComponent: () => import('./features/portal.component').then(m => m.PortalComponent) },
  { path: 'pc', component: HomeComponent },
  { path: 'pc/games', component: HomeComponent },
  { path: 'explorar', pathMatch: 'full', redirectTo: 'pc/games' },
  { path: 'pc/game/:slug', component: GameDetailComponent },
  { path: 'login', component: AuthPageComponent, data: { mode: 'login' } },
  { path: 'cadastro', component: AuthPageComponent, data: { mode: 'register' } },
  { path: 'jogo/:id', component: GameDetailComponent },
  { path: 'pesquisa', component: HomeComponent },
  { path: 'favoritos', component: AccountPageComponent, data: { mode: 'favoritos' } },
  { path: 'carrinho', component: AccountPageComponent, data: { mode: 'carrinho' } },
  { path: 'biblioteca', component: AccountPageComponent, data: { mode: 'biblioteca' } },
  { path: 'perfil', pathMatch: 'full', redirectTo: 'profile' },
  { path: 'profile', component: AccountPageComponent, data: { mode: 'perfil', tab: 'overview' } },
  { path: 'profile/pc', component: AccountPageComponent, data: { mode: 'perfil', tab: 'pc' } },
  { path: 'profile/retro', component: AccountPageComponent, data: { mode: 'perfil', tab: 'retro' } },
  { path: 'profile/favorites', component: AccountPageComponent, data: { mode: 'perfil', tab: 'favorites' } },
  { path: 'profile/downloads', component: AccountPageComponent, data: { mode: 'perfil', tab: 'downloads' } },
  { path: 'profile/settings', component: AccountPageComponent, data: { mode: 'perfil', tab: 'settings' } },
  { path: 'downloads', pathMatch: 'full', redirectTo: 'profile/downloads' },
  { path: 'admin', loadComponent: () => import('./features/admin-entry.component').then(m => m.AdminEntryComponent) },
  { path: 'retro', loadChildren: () => import('./features/retro/retro.routes').then(m => m.retroRoutes) },
  { path: '**', loadComponent: () => import('./features/not-found.component').then(m => m.NotFoundComponent) }
];
