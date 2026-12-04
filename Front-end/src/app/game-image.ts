import { API_URL } from './api.config';
import type { Game } from './games.service';

export function gameImageUrl(game: Game): string {
  const url = game.imagem_url_publica?.trim() || game.imagem?.trim();
  if (!url) return 'assets/default_game.svg';
  return url.startsWith('/') && !url.startsWith('//') ? `${API_URL}${url}` : url;
}
