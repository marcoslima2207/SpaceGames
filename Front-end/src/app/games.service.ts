import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Observable, map } from 'rxjs';
import { API_URL } from './api.config';

export interface Game {
  id: number;
  titulo: string;
  descricao: string;
  preco: number | string;
  gratuito: boolean;
  destaque: boolean;
  imagem_url_publica?: string;
  imagem?: string;
  categoria?: number | null;
  categoria_nome?: string;
  desenvolvedor?: string;
  avaliacao?: number | string;
  nota_media_comunidade?: number | string | null;
  avaliacoes_count?: number;
  ano_lancamento?: number;
  data_criacao?: string;
  download_disponivel?: boolean;
  download_status?: 'verified' | 'external' | 'unavailable';
  plataforma_slug?: string | null;
  plataforma_nome?: string | null;
  slug_retro?: string | null;
  slug_pc?: string | null;
  licenca?: string;
  regiao?: string;
  idioma?: string;
  formato?: string;
  tamanho_bytes?: number | null;
  instrucoes?: string;
  requisitos_minimos?: string;
  requisitos_recomendados?: string;
  capturas_retro?: { url: string; alt: string }[];
  versoes?: RetroVersion[];
  banner_retro?: string | null;
  preview_only?: boolean;
  showcase_only?: boolean;
}

export interface RetroVersion {
  id: number;
  nome_original: string;
  regiao: string;
  idioma: string;
  revisao: string;
  formato: string;
  tamanho?: number;
  licenca: string;
  fonte_licenca: string;
  arquivos: { indice: number; nome: string; tamanho?: number }[];
}

export interface Platform {
  nome: string;
  slug: string;
  descricao: string;
  imagem_url: string;
  total: number;
}

export interface Emulator {
  nome: string;
  site: string;
  guia: string;
  sistemas: string;
  plataformas: string[];
}

export interface DownloadEntry {
  id: number;
  game_id: number | null;
  title: string;
  area: 'pc' | 'retro';
  platform: string | null;
  date: string;
}

export interface CollectionFilters {
  area: string;
  platform: string;
  date: string;
}

export function gameRoute(game: Game): (string | number)[] {
  return game.plataforma_slug && game.slug_retro ? ['/retro/game', game.slug_retro]
    : game.slug_pc ? ['/pc/game', game.slug_pc] : ['/jogo', game.id];
}

export interface Pilot {
  id: string;
  name: string;
  level: number;
  sheet: number;
  slot: number;
}

export interface PlayerProgress {
  xp: number;
  level: number;
  xp_in_level: number;
  xp_per_level: number;
  mission_xp: number;
  mission_complete: boolean;
}

export interface AccountSummary {
  user: {
    username: string;
    email: string;
    first_name: string;
    date_joined: string;
    avatar_url?: string | null;
    pilot?: Pilot | null;
    bio?: string;
    banner_url?: string | null;
  };
  progress: PlayerProgress;
  pilots?: Pilot[];
  total_downloads?: number;
  activities?: { type: 'library' | 'favorite' | 'review' | 'download'; title: string; date: string }[];
  favoritos: Game[];
  biblioteca: Game[];
  carrinho: { id: number; jogo: Game; quantidade: number; subtotal: number | string }[];
}

export interface Review {
  id: number;
  jogo: number;
  usuario_nome: string;
  nota: number;
  comentario: string;
  data_criacao: string;
}

@Injectable({ providedIn: 'root' })
export class GamesService {
  private readonly http = inject(HttpClient);

  getGames(): Observable<Game[]> {
    return this.http.get<Game[] | { results: Game[] }>(`${API_URL}/api/jogos/`).pipe(
      map((response) => Array.isArray(response) ? response : response.results)
    );
  }

  getAccountSummary(): Observable<AccountSummary> {
    const token = localStorage.getItem('spacegames_access') || '';
    return this.http.get<AccountSummary>(`${API_URL}/api/auth/me/`, {
      headers: new HttpHeaders({ Authorization: `Bearer ${token}` })
    });
  }

  updateAccount(name: string, avatar: File | null, removeAvatar: boolean, bio: string, banner: File | null, removeBanner: boolean): Observable<AccountSummary> {
    const data = new FormData();
    data.set('first_name', name);
    if (avatar) data.set('avatar', avatar);
    if (removeAvatar) data.set('remove_avatar', 'true');
    data.set('bio', bio);
    if (banner) data.set('banner', banner);
    if (removeBanner) data.set('remove_banner', 'true');
    return this.http.patch<AccountSummary>(`${API_URL}/api/auth/me/`, data, { headers: this.authHeaders() });
  }

  changePassword(oldPassword: string, password: string, confirmation: string): Observable<void> {
    return this.http.post<void>(`${API_URL}/api/auth/password/`, {
      old_password: oldPassword, new_password1: password, new_password2: confirmation
    });
  }

  getRetroGames(filters: { q?: string; platform?: string; sort?: string; category?: string } = {}): Observable<Game[]> {
    return this.http.get<Game[]>(`${API_URL}/api/retro/games/`, { params: this.params(filters) });
  }

  getRetroPage(filters: { q?: string; platform?: string; sort?: string; category?: string; region?: string; page: string }) {
    return this.http.get<{ count: number; results: Game[]; preview?: boolean; preview_downloads?: boolean; showcase?: boolean }>(`${API_URL}/api/retro/games/`, { params: this.params(filters) });
  }

  getRetroGame(slug: string): Observable<Game> {
    return this.http.get<Game>(`${API_URL}/api/retro/games/${encodeURIComponent(slug)}/`);
  }

  getPlatforms(): Observable<Platform[]> {
    return this.http.get<Platform[]>(`${API_URL}/api/retro/platforms/`);
  }

  getRetroCategories(): Observable<{ nome: string; slug: string }[]> {
    return this.http.get<{ nome: string; slug: string }[]>(`${API_URL}/api/retro/categories/`);
  }

  getEmulators(platform = ''): Observable<Emulator[]> {
    return this.http.get<Emulator[]>(`${API_URL}/api/retro/emulators/`, { params: this.params({ platform }) });
  }

  getFavorites(filters: CollectionFilters): Observable<Game[]> {
    return this.http.get<Game[]>(`${API_URL}/api/favorites/`, { params: this.params({ ...filters, date: '' }) });
  }

  getDownloads(filters: CollectionFilters, page: number): Observable<{ count: number; results: DownloadEntry[] }> {
    return this.http.get<{ count: number; results: DownloadEntry[] }>(`${API_URL}/api/downloads/`, {
      params: this.params({ ...filters, page: String(page) })
    });
  }

  private params(filters: Record<string, string | undefined>): HttpParams {
    return new HttpParams({ fromObject: Object.fromEntries(
      Object.entries(filters).filter((entry): entry is [string, string] => Boolean(entry[1]))
    ) });
  }

  equipPilot(pilotId: string): Observable<AccountSummary> {
    return this.http.patch<AccountSummary>(`${API_URL}/api/auth/me/`, { pilot_id: pilotId }, { headers: this.authHeaders() });
  }

  claimDailyMission(): Observable<PlayerProgress> {
    return this.http.post<PlayerProgress>(`${API_URL}/api/auth/mission/`, {}, { headers: this.authHeaders() });
  }

  toggleFavorite(gameId: number): Observable<{ account: AccountSummary }> {
    return this.http.post<{ account: AccountSummary }>(`${API_URL}/api/jogos/${gameId}/favorito/`, {}, { headers: this.authHeaders() });
  }

  addToCart(gameId: number): Observable<{ account: AccountSummary }> {
    return this.http.post<{ account: AccountSummary }>(`${API_URL}/api/jogos/${gameId}/carrinho/`, {}, { headers: this.authHeaders() });
  }

  addFreeGame(gameId: number): Observable<{ account: AccountSummary }> {
    return this.http.post<{ account: AccountSummary }>(`${API_URL}/api/jogos/${gameId}/gratuito/`, {}, { headers: this.authHeaders() });
  }

  checkout(confirmSimulation: boolean): Observable<unknown> {
    return this.http.post(`${API_URL}/api/carrinho/finalizar/`, {
      confirm_simulation: confirmSimulation
    }, { headers: this.authHeaders() });
  }

  prepareDownload(gameId: number, selected?: { version: number; part: number }, driveConfirmed = false) {
    return this.http.post<{ path: string; requires_confirmation?: never } | { requires_confirmation: true }>(
      API_URL + '/api/jogos/' + gameId + '/download/',
      { ...selected, inline_confirmation: true, drive_confirmed: driveConfirmed },
      { headers: this.authHeaders() },
    );
  }

  preparePublicRetroDownload(slug: string, selected: { version: number; part: number }, driveConfirmed = false) {
    return this.http.post<{ path: string; requires_confirmation?: never } | { requires_confirmation: true }>(
      `${API_URL}/api/retro/games/${encodeURIComponent(slug)}/download/`,
      { ...selected, inline_confirmation: true, drive_confirmed: driveConfirmed },
    );
  }

  removeFromCart(itemId: number): Observable<unknown> {
    return this.http.delete(`${API_URL}/api/carrinho/${itemId}/`, { headers: this.authHeaders() });
  }

  getReviews(gameId: number): Observable<Review[]> {
    return this.http.get<Review[]>(`${API_URL}/api/jogos/${gameId}/avaliacoes/`);
  }

  saveReview(gameId: number, nota: number, comentario: string): Observable<Review> {
    return this.http.post<Review>(`${API_URL}/api/jogos/${gameId}/avaliacoes/`, { nota, comentario }, { headers: this.authHeaders() });
  }

  private authHeaders(): HttpHeaders {
    return new HttpHeaders({ Authorization: `Bearer ${localStorage.getItem('spacegames_access') || ''}` });
  }
}
