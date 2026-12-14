import json
import re
import time
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


FOLDER = 'application/vnd.google-apps.folder'
DRIVE_ID = re.compile(r'[A-Za-z0-9_-]{1,160}')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_url(url, headers, timeout=25):
    request = Request(url, headers=headers)
    for attempt in range(4):
        try:
            with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
                return response.read()
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == 3:
                raise
            retry_after = error.headers.get('Retry-After', '')
            time.sleep(min(int(retry_after), 30) if retry_after.isdecimal() else 2 ** attempt)
        except (URLError, OSError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


class PublicFolder(HTMLParser):
    """Read the entries rendered by the public Drive embed, without file contents."""

    def __init__(self):
        super().__init__()
        self.entries = []
        self.title = False
        self.entry = None
        self.inside_listing = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        classes = fields.get('class', '').split()
        if 'flip-entries' in classes:
            self.inside_listing = True
        if 'flip-entry' in classes:
            self.entry = {}
        if self.entry is None:
            return
        if tag == 'a' and fields.get('href'):
            href = urlsplit(fields['href'])
            if href.scheme == 'https' and href.netloc == 'drive.google.com':
                match = re.match(r'/(drive/folders|file/d)/([A-Za-z0-9_-]{1,160})(?:/|$)', href.path)
                if match:
                    kind, item_id = match.groups()
                    self.entry['id'] = item_id
                    if kind == 'drive/folders':
                        self.entry['mimeType'] = FOLDER
        if tag == 'img' and '/type/' in fields.get('src', ''):
            self.entry.setdefault('mimeType', fields['src'].split('/type/', 1)[1])
        if 'flip-entry-title' in classes:
            self.title = True
            self.entry['name'] = ''

    def handle_data(self, data):
        if self.title:
            self.entry['name'] += data

    def handle_endtag(self, tag):
        if tag == 'div' and self.title:
            self.title = False
            if self.entry.get('id') and self.entry.get('name'):
                self.entries.append(self.entry)
            self.entry = None


def public_children(folder_id):
    if not DRIVE_ID.fullmatch(folder_id):
        raise ValueError('Identificador de pasta inválido.')
    url = 'https://drive.google.com/embeddedfolderview?' + urlencode({'id': folder_id})
    parsed = PublicFolder()
    parsed.feed(read_url(url, {'User-Agent': 'Mozilla/5.0'}).decode('utf-8'))
    if not parsed.inside_listing:
        raise ValueError('O Drive não retornou uma listagem pública para a pasta.')
    return parsed.entries


def api_children(folder_id, api_key='', access_token=''):
    if not DRIVE_ID.fullmatch(folder_id):
        raise ValueError('Identificador de pasta inválido.')
    headers = {'Authorization': f'Bearer {access_token}'} if access_token else {'X-goog-api-key': api_key}
    params = {
        'q': f"'{folder_id}' in parents and trashed = false",
        'pageSize': 1000, 'supportsAllDrives': 'true', 'includeItemsFromAllDrives': 'true',
        'fields': 'nextPageToken,incompleteSearch,files(id,name,mimeType,size,md5Checksum,sha256Checksum,'
                  'modifiedTime,resourceKey,permissions(type,role,deleted),capabilities(canDownload))',
    }
    seen_tokens = set()
    while True:
        data = json.loads(read_url('https://www.googleapis.com/drive/v3/files?' + urlencode(params), headers))
        if data.get('incompleteSearch'):
            raise ValueError('A API retornou uma listagem incompleta.')
        yield from data.get('files', [])
        if not (token := data.get('nextPageToken')):
            return
        if token in seen_tokens:
            raise ValueError('A API repetiu o token de paginação.')
        seen_tokens.add(token)
        params['pageToken'] = token
