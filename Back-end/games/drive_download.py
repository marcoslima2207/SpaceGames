from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.utils.html import format_html
from django.utils.http import parse_header_parameters
from django.utils.text import slugify

_DRIVE_VALUE = re.compile(r'[A-Za-z0-9_-]{1,160}')
_DRIVE_HOSTS = {'drive.google.com', 'drive.usercontent.google.com', 'drive.googleusercontent.com'}
_DOWNLOAD_ERROR = 'O arquivo do jogo está indisponível para download direto.'
_CONFIRM_ENDPOINT = 'https://drive.usercontent.google.com/download'


class DriveConfirmationForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'form':
            self.inside = (
                attributes.get('id') == 'download-form'
                and attributes.get('action') == _CONFIRM_ENDPOINT
                and (attributes.get('method') or '').lower() == 'get'
            )
        if self.inside and tag == 'input' and attributes.get('type') == 'hidden':
            name, value = attributes.get('name'), attributes.get('value') or ''
            if name in {'id', 'export', 'confirm', 'uuid'} and _DRIVE_VALUE.fullmatch(value):
                self.fields[name] = value

    def handle_endtag(self, tag):
        if tag == 'form':
            self.inside = False

    def matches(self, file_id):
        return (
            self.fields.get('id') == file_id
            and self.fields.get('export') == 'download'
            and 'confirm' in self.fields
            and 'uuid' in self.fields
        )


def confirmation_page(game, confirmation_url):
    return HttpResponse(format_html(
        '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Confirmar download · SpaceGames</title><main>'
        '<h1>Confirmar download</h1><p>{}</p>'
        '<p>O Google Drive informa que não consegue verificar este arquivo devido ao tamanho.</p>'
        '<p><a href="{}">Confirmar e baixar pelo SpaceGames</a></p></main></html>',
        game.titulo, confirmation_url,
    ))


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


def drive_download(game, *, confirmation_url=None, confirmed=False):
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

    opener = build_opener(DriveRedirectHandler())
    try:
        upstream = opener.open(Request(url, headers=headers), timeout=20)
        if (confirmation_url and not settings.GOOGLE_DRIVE_API_KEY
                and upstream.headers.get_content_type() == 'text/html'):
            with upstream:
                form = DriveConfirmationForm()
                form.feed(upstream.read(65536).decode('utf-8', errors='replace'))
            if not form.matches(file_id):
                raise Http404(_DOWNLOAD_ERROR)
            if not confirmed:
                return confirmation_page(game, confirmation_url)
            if resource_key:
                form.fields['resourcekey'] = resource_key
            url = f'{_CONFIRM_ENDPOINT}?{urlencode(form.fields)}'
            upstream = opener.open(Request(url, headers=headers), timeout=20)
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
