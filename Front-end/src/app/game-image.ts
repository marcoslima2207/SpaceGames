import { API_URL } from './api.config';
import type { Game } from './games.service';
import { findGameplayAlbum } from './gameplay-gallery/gameplay-catalog';

export function gameImageUrl(game: Game): string {
  const url = game.imagem_url_publica?.trim() || game.imagem?.trim();
  if ((!game.plataforma_slug || game.plataforma_slug === 'wii') && (!url || url.endsWith('/default_game.svg'))) {
    const album = findGameplayAlbum(game.titulo);
    if (album?.cover) return `assets/gameplay/${album.folder}/${album.cover}`;
  }
  if (!url) return 'assets/default_game.svg';
  return url.startsWith('/') && !url.startsWith('//') ? `${API_URL}${url}` : url;
}
