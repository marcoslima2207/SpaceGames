from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.http import FileResponse, Http404
from django.utils.http import parse_header_parameters
from django.utils.text import slugify

_DRIVE_VALUE = re.compile(r'[A-Za-z0-9_-]{1,160}')
_DRIVE_HOSTS = {'drive.google.com', 'drive.usercontent.google.com', 'drive.googleusercontent.com'}
_DOWNLOAD_ERROR = 'O arquivo do jogo está indisponível para download direto.'


def drive_file(link):
    if not link:
        return None
    try:
        url = urlsplit(link)
        if url.scheme != 'https' or url.netloc.lower() not in _DRIVE_HOSTS:
            return None
    except ValueError:
        return None
    params = parse_qs(url.query)
    match = re.fullmatch(r'/file/d/([A-Za-z0-9_-]+)(?:/(?:view|edit|preview))?/?', url.path)
    file_id = match[1] if match else params.get('id', [''])[0] if url.path in ('/open', '/uc', '/download') else ''
    resource_key = params.get('resourcekey', [''])[0]
    if not _DRIVE_VALUE.fullmatch(file_id) or (resource_key and not _DRIVE_VALUE.fullmatch(resource_key)):
        return None
    return file_id, resource_key


class DriveRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != 'https' or target.netloc.lower() not in _DRIVE_HOSTS:
            return None
        if req.has_header('X-goog-api-key'):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def drive_download(game):
    source = drive_file(game.link_download)
    if source is None:
        raise Http404(_DOWNLOAD_ERROR)
    file_id, resource_key = source
    headers = {'Accept-Encoding': 'identity'}

    if settings.GOOGLE_DRIVE_API_KEY:
        url = f'https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true'
        headers['X-goog-api-key'] = settings.GOOGLE_DRIVE_API_KEY
        if resource_key:
            headers['X-Goog-Drive-Resource-Keys'] = f'{file_id}/{resource_key}'
    else:
        params = {'id': file_id, 'export': 'download'}
        if resource_key:
            params['resourcekey'] = resource_key
        url = 'https://drive.google.com/uc?' + urlencode(params)

    try:
        upstream = build_opener(DriveRedirectHandler()).open(Request(url, headers=headers), timeout=20)
    except (URLError, OSError, ValueError) as error:
        raise Http404(_DOWNLOAD_ERROR) from error

    content_type = upstream.headers.get_content_type()
    disposition, metadata = parse_header_parameters(upstream.headers.get('Content-Disposition', ''))
    if (upstream.status != 200 or content_type in {'text/html', 'application/xhtml+xml', 'application/json'}
            or (not settings.GOOGLE_DRIVE_API_KEY and disposition != 'attachment')):
        upstream.close()
        raise Http404(_DOWNLOAD_ERROR)

    name = metadata.get('filename') or f'{slugify(game.titulo) or "jogo"}.bin'
    name = Path(name.replace('\\', '/')).name
    if name in ('', '.', '..') or any(ord(char) < 32 for char in name):
        name = 'jogo.bin'
    response = FileResponse(upstream, as_attachment=True, filename=name, content_type='application/octet-stream')
    response.block_size = 64 * 1024
    size = upstream.headers.get('Content-Length', '')
    if size.isascii() and size.isdecimal():
        response['Content-Length'] = size
    return response
