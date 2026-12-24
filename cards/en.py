# Títulos, sinopses, logos e pôsteres em inglês: o Jellyfin guarda um idioma só (o da biblioteca), a Central mostra dois.
# Texto: Sonarr/Radarr (metadado deles é em inglês; filme fora do Radarr sai do lookup). Logo/pôster: TMDb via Jellyfin.
# Tudo em segundo plano com cache em /data/en.json; sem as chaves, a Central mostra só o idioma da biblioteca.
# Env (opcionais): SONARR_URL, SONARR_KEY, RADARR_URL, RADARR_KEY
import json, os, re, threading, time, urllib.parse, urllib.request
import jf

FILE = os.environ.get('EN_CACHE', '/data/en.json')
WEEK = 7 * 86400
try:
    with open(FILE) as f: DB = json.load(f)
except Exception: DB = {}

# gêneros do TMDb: pt-BR da biblioteca -> inglês; os três que o TMDb não traduz ganham português
GEN_EN = {'Animação': 'Animation', 'Aventura': 'Adventure', 'Ação': 'Action', 'Comédia': 'Comedy', 'Documentário': 'Documentary',
          'Família': 'Family', 'Fantasia': 'Fantasy', 'Ficção científica': 'Science Fiction', 'Guerra': 'War', 'História': 'History',
          'Mistério': 'Mystery', 'Música': 'Music', 'Terror': 'Horror', 'Faroeste': 'Western', 'Cinema TV': 'TV Movie',
          'Infantil': 'Kids', 'Novela': 'Soap', 'Notícias': 'News'}
GEN_PT = {'Action & Adventure': 'Ação e aventura', 'Sci-Fi & Fantasy': 'Ficção e fantasia', 'War & Politics': 'Guerra e política',
          'Kids': 'Infantil', 'Soap': 'Novela', 'News': 'Notícias', 'Talk': 'Entrevistas', 'Reality': 'Reality show'}


def arr(app, path, **q):
    url, key = os.environ.get(app + '_URL', '').rstrip('/'), os.environ.get(app + '_KEY', '')
    if not url or not key: return None
    req = urllib.request.Request(f'{url}/api/v3{path}?{urllib.parse.urlencode(q)}', headers={'X-Api-Key': key})
    with urllib.request.urlopen(req, timeout=40) as r: return json.load(r)


def art(iid, kind, size):
    """Imagem em inglês do TMDb (a mais votada vem primeiro), direto do CDN."""
    r = jf.call(f'/Items/{iid}/RemoteImages', type=kind, IncludeAllLanguages='true', timeout=40)
    u = next((i['Url'] for i in r.get('Images', []) if i.get('Language') == 'en' and i.get('ProviderName') == 'TheMovieDb'), '')
    return re.sub(r'/t/p/original/', f'/t/p/{size}/', u)


def apply(it, m):
    """Põe em `it` os gêneros em português e o bloco `en` com o que muda em inglês."""
    raw = (m.get('Genres') or [])[:3]
    it['genres'] = [GEN_PT.get(g, g) for g in raw]
    en = {'genres': [GEN_EN.get(g, g) for g in raw]}
    d = DB.get(m.get('SeriesId') if it['type'] == 'episode' else m['Id'])
    if d:
        if d.get('title'): en['title'] = re.sub(r'\s*\((US|UK)\)$', '', d['title'])   # sufixo que o Sonarr usa pra desempatar
        if d.get('poster'): en['poster'] = d['poster']
        if it['type'] == 'episode':
            t, o = d.get('eps', {}).get(f"{it.get('season')}x{it.get('episode')}", ('', ''))
            if t: en['eptitle'] = t
            if o: en['epsummary'] = en['summary'] = o
        else:
            if d.get('summary'): en['summary'] = d['summary']
            # sem logo em inglês e com título diferente, o nome em texto ganha do logo em português
            en['logo'] = d.get('logo') or (it['logo'] if d.get('title') in (None, '', it['title']) else '')
    it['en'] = en


def _save():
    with open(FILE + '.tmp', 'w') as f: json.dump(DB, f, ensure_ascii=False)
    os.replace(FILE + '.tmp', FILE)


_syncing = threading.Lock()
def sync():
    with _syncing: _sync()


def _sync():
    now, n = time.time(), 0
    have = {}
    for e in jf._items(IncludeItemTypes='Episode', Fields='ParentId', EnableImages='false'):
        have.setdefault(e.get('SeriesId'), set()).add(f"{e.get('ParentIndexNumber')}x{e.get('IndexNumber')}")
    items = jf._items(IncludeItemTypes='Movie,Series', Fields='ProviderIds')
    sonarr = radarr = None
    for m in items:
        iid, ids, old = m['Id'], m.get('ProviderIds') or {}, DB.get(m['Id'])
        serie = m['Type'] == 'Series'
        x = ids.get('Tvdb' if serie else 'Tmdb') or ''   # id mudou = o Jellyfin trocou a identificação: o que está guardado é de outro título
        # refaz: item novo ou reidentificado, uma vez por semana, ou série com episódio ainda sem inglês (no máximo a cada 6 h)
        miss = serie and bool(have.get(iid, set()) - set((old or {}).get('eps', {})))
        if old and old.get('x') == x and now - old['t'] < (6 * 3600 if miss else WEEK): continue
        try:
            d = {'t': now, 'x': x}
            if serie and ids.get('Tvdb'):
                if sonarr is None: sonarr = {str(x['tvdbId']): x for x in arr('SONARR', '/series') or []}
                s = sonarr.get(ids['Tvdb']) or next(iter(arr('SONARR', '/series/lookup', term='tvdb:' + ids['Tvdb']) or []), None)
                if s:
                    d.update(title=jf._clean(s.get('title')), summary=s.get('overview') or '')
                    if s.get('id'):
                        d['eps'] = {f"{e['seasonNumber']}x{e['episodeNumber']}": [e.get('title') or '', e.get('overview') or '']
                                    for e in arr('SONARR', '/episode', seriesId=s['id']) or []
                                    if f"{e['seasonNumber']}x{e['episodeNumber']}" in have.get(iid, ())}
            elif not serie and ids.get('Tmdb'):
                if radarr is None: radarr = {str(x['tmdbId']): x for x in arr('RADARR', '/movie') or []}
                f = radarr.get(ids['Tmdb']) or arr('RADARR', '/movie/lookup/tmdb', tmdbId=ids['Tmdb'])
                if isinstance(f, list): f = f[0] if f else None
                if f: d.update(title=jf._clean(f.get('title')), summary=f.get('overview') or '')
            if ids.get('Tmdb'): d['logo'], d['poster'] = art(iid, 'Logo', 'w500'), art(iid, 'Primary', 'w342')
            DB[iid] = d; n += 1
            if n % 10 == 0: _save()
            time.sleep(.3)
        except Exception as e: print('en', m.get('Name'), e, flush=True)
    live = {m['Id'] for m in items}
    gone = [k for k in DB if k not in live] if items else []
    for k in gone: del DB[k]
    if n or gone: _save(); jf.invalidate(); print(f'en: {n} atualizados, {len(DB)} no cache', flush=True)


def loop():
    while True:
        try: sync()
        except Exception as e: print('en sync', e, flush=True)
        time.sleep(1800)

def start(): threading.Thread(target=loop, daemon=True).start()
