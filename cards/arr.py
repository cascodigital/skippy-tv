# Pedidos (24/12/2026): a BUSCA da Central acha o que NÃO está na biblioteca e pede pro Radarr (filmes) e pro Sonarr (séries).
# Quem procura, baixa e arquiva são eles; aqui só: busca, um perfil de qualidade próprio ("Skippy TV"), o pedido e o andamento.
# Os perfis que o dono já tinha nunca são alterados. Ajustes e pedidos ficam em /data/arr.json.
# Env: as mesmas do en.py (SONARR_URL, SONARR_KEY, RADARR_URL, RADARR_KEY). Sem elas a função não aparece. REQUESTS=off desliga.
# RADARR_PROFILE / SONARR_PROFILE = nome de um perfil do dono: usa ele como está, no lugar do perfil do Skippy.
import json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import jf, en

FILE = os.environ.get('ARR_FILE', '/data/arr.json')
DEF = {'res': '2160', 'fb': 'yes', 'capm': 50, 'caps': 150}
OPT = {'res': ('2160', '1080'), 'fb': ('no', 'yes', 'any'),          # fb: se não achar -> nada | a outra resolução | também 720p/DVD
       'capm': (10, 20, 30, 50, 80, 120, 0), 'caps': (50, 100, 150, 250, 400, 0)}   # GB; 0 = sem teto
APPS = {'m': 'RADARR', 's': 'SONARR'}
GEN = {v: k for k, v in en.GEN_EN.items()}
KEY_RE = r'[ms]:\d{1,9}'
READY_DAYS = 3          # pedido pronto some da fileira depois disso

_lock = threading.RLock()
_plock = threading.Lock()
try:
    with open(FILE) as f: DB = json.load(f)
except Exception: DB = {}
DB = {'set': dict(DEF, **{k: v for k, v in DB.get('set', {}).items() if k in DEF}), 'req': DB.get('req', [])}


def has(k): return bool(os.environ.get(APPS[k] + '_URL') and os.environ.get(APPS[k] + '_KEY'))
def on(): return os.environ.get('REQUESTS', '').lower() != 'off' and (has('m') or has('s'))
def own(k): return os.environ.get(APPS[k] + '_PROFILE', '').strip()
def cfg(): return {'m': has('m'), 's': has('s'), 'pm': own('m'), 'ps': own('s')} if on() else None


def call(k, path, body=None, method=None, timeout=40, **q):
    a = APPS[k]
    u = os.environ[a + '_URL'].rstrip('/') + '/api/v3' + path + ('?' + urllib.parse.urlencode(q) if q else '')
    req = urllib.request.Request(u, method=method or ('POST' if body is not None else 'GET'),
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'X-Api-Key': os.environ[a + '_KEY'], 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        t = r.read()
        return json.loads(t) if t[:1] in (b'{', b'[') else None


def _save():
    with _lock:
        with open(FILE + '.tmp', 'w') as f: json.dump(DB, f, ensure_ascii=False)
        os.replace(FILE + '.tmp', FILE)


# ---------------- perfil de qualidade próprio ----------------
Q1080 = ('HDTV-1080p', 'WEB 1080p', 'Bluray-1080p', 'Remux-1080p')      # Remux só no Radarr: em série é grande demais
Q2160 = ('HDTV-2160p', 'WEB 2160p', 'Bluray-2160p', 'Remux-2160p')
QLOW = ('SDTV', 'WEB 480p', 'DVD', 'Bluray-480p', 'Bluray-576p', 'HDTV-720p', 'WEB 720p', 'Bluray-720p')   # nunca CAM/telesync
CF = 'Skippy TV: over the size limit'

def _wanted(q):
    """Nome do perfil e qualidades aceitas, da pior pra melhor. q: '' (ajustes) | '1080' | '2160' | 'any'."""
    s = DB['set']
    if q == '1080': return 'Skippy TV 1080p', Q1080
    if q == '2160': return 'Skippy TV 4K', Q2160
    best, other = (Q2160, Q1080) if s['res'] == '2160' else (Q1080, Q2160)
    if q == 'any': return 'Skippy TV any', QLOW + other + best
    return 'Skippy TV', {'no': best, 'yes': other + best, 'any': QLOW + other + best}[s['fb']]


def _size_format(k, cap):
    """Formato personalizado que marca o que passa do teto. O tamanho é o do lançamento (filme, episódio ou pacote da temporada)."""
    cur = next((c for c in call(k, '/customformat') if c['name'] == CF), None)
    if not cap: return cur and cur['id']
    spec = next(x for x in call(k, '/customformat/schema') if x['implementation'] == 'SizeSpecification')
    spec = {f: spec[f] for f in ('implementation', 'implementationName', 'negate', 'fields')}
    spec.update(name='size', required=True, fields=[dict(f, value={'min': cap, 'max': 100000}[f['name']]) for f in spec['fields']])
    body = {'name': CF, 'includeCustomFormatWhenRenaming': False, 'specifications': [spec]}
    if not cur: return call(k, '/customformat', body)['id']
    now = {f['name']: f['value'] for f in (cur['specifications'] or [{'fields': []}])[0]['fields']}
    if now.get('min') != cap: call(k, f"/customformat/{cur['id']}", dict(body, id=cur['id']), 'PUT')
    return cur['id']


def profile(k, q=''):
    """Id do perfil a usar; cria ou acerta o do Skippy conforme os ajustes. Perfil do dono (*_PROFILE no .env) vai como está."""
    mine = own(k)
    with _plock:
        have = call(k, '/qualityprofile')
        if mine and not q:
            p = next((p for p in have if p['name'] == mine), None)
            if p: return p['id']
            raise RuntimeError(f'{APPS[k]}_PROFILE: não existe o perfil "{mine}"')
        cf = _size_format(k, DB['set']['capm' if k == 'm' else 'caps'])
        name, want = _wanted(q)
        p = call(k, '/qualityprofile/schema')
        label = lambda i: i.get('name') or i['quality']['name']
        byname = {label(i): i for i in p['items']}
        use = [n for n in want if n in byname]
        items = [i for i in p['items'] if label(i) not in use]
        for i in items:
            i['allowed'] = False
            for x in i.get('items') or []: x['allowed'] = False
        for n in use:
            i = byname[n]; i['allowed'] = True
            for x in i.get('items') or []: x['allowed'] = True
            items.append(i)
        top = byname[use[-1]]
        cap = DB['set']['capm' if k == 'm' else 'caps']
        p.update(name=name, items=items, upgradeAllowed=False, cutoff=top.get('id') or top['quality']['id'], minFormatScore=0)
        p['formatItems'] = [dict(f, score=-10000 if cap and f['format'] == cf else 0) for f in p.get('formatItems') or []]
        old = next((x for x in have if x['name'] == name), None)
        if old:
            sig = lambda x: json.dumps([[(label(i), i['allowed']) for i in x['items']], x['cutoff'], sorted((f['format'], f['score']) for f in x['formatItems'])])
            if sig(old) != sig(p): call(k, f"/qualityprofile/{old['id']}", dict(p, id=old['id']), 'PUT')
            return old['id']
        return call(k, '/qualityprofile', p)['id']


def root(k):
    r = [x for x in call(k, '/rootfolder') if x.get('accessible')]
    if not r: raise RuntimeError('sem pasta raiz')
    return max(r, key=lambda x: x.get('freeSpace') or 0)


# ---------------- busca ----------------
_ids = {'t': 0, 'v': {}}
def _library(fresh=False):
    """O que o Jellyfin já tem: 'm:<tmdb>' / 's:<tvdb>' / 't:<tmdb da série>' -> id do item."""
    if not fresh and time.time() - _ids['t'] < 60: return _ids['v']
    v = {}
    for m in jf._items(IncludeItemTypes='Movie,Series', Fields='ProviderIds'):
        p = m.get('ProviderIds') or {}
        if m['Type'] == 'Movie' and p.get('Tmdb'): v['m:' + p['Tmdb']] = m['Id']
        if m['Type'] == 'Series':
            if p.get('Tvdb'): v['s:' + p['Tvdb']] = m['Id']
            if p.get('Tmdb'): v['t:' + p['Tmdb']] = m['Id']
    _ids.update(t=time.time(), v=v)
    return v


def _image(x, kind, size):
    u = next((i.get('remoteUrl') or '' for i in x.get('images') or [] if i.get('coverType') == kind), '')
    if not u.startswith('https://'): return ''
    u = u.replace('/t/p/original/', f'/t/p/{size}/')
    return re.sub(r'(artworks\.thetvdb\.com/.+?)(?<!_t)\.(jpg|png)$', r'\1_t.\2', u) if kind == 'poster' else u   # _t = miniatura do TheTVDB


def _item(k, x):
    r = x.get('ratings') or {}
    rate = (r.get('imdb') or r.get('tmdb') or {}).get('value') if k == 'm' else r.get('value')
    return {'src': 'arr', 'type': 'movie' if k == 'm' else 'show', 'key': f"{k}:{x['tmdbId'] if k == 'm' else x['tvdbId']}", 'tmdb': x.get('tmdbId') or 0,
            'title': jf._clean(x.get('title')), 'orig': x.get('originalTitle') or '', 'year': x.get('year') or 0, 'summary': x.get('overview') or '',
            'poster': _image(x, 'poster', 'w342'), 'art': _image(x, 'fanart', 'w1280'), 'genres': (x.get('genres') or [])[:3],
            'gpt': [GEN.get(g) or en.GEN_PT.get(g, g) for g in (x.get('genres') or [])[:3]],
            'rating': round(rate, 1) if rate else 0, 'dur': x.get('runtime') or 0, 'yt': x.get('youTubeTrailerId') or '',
            'seasons': [s['seasonNumber'] for s in x.get('seasons') or [] if s['seasonNumber'] > 0]}


def _pt(kind, name='', tmdb=None):
    """Título e sinopse em português: o Jellyfin já fala com o TMDb, então não precisa de outra chave."""
    si = {'Name': name, 'MetadataLanguage': 'pt-BR', 'MetadataCountryCode': 'BR'}
    if tmdb: si['ProviderIds'] = {'Tmdb': str(tmdb)}
    r = jf.call('/Items/RemoteSearch/' + kind, {'SearchInfo': si, 'SearchProviderName': 'TheMovieDb', 'IncludeDisabledProviders': True}, timeout=12)
    return {(x.get('ProviderIds') or {}).get('Tmdb'): x for x in r or []}


def _try(f, *a, **q):
    try: return f(*a, **q)
    except Exception as e: print('arr', getattr(f, '__name__', ''), a[:2], str(e)[:160], flush=True); return None


_search = {}
def norm(t):
    import unicodedata
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in unicodedata.normalize('NFD', (t or '').lower()) if unicodedata.category(c) != 'Mn')).strip()

def search(q):
    q = (q or '').strip()[:80]
    if len(q) < 2 or not on(): return {'q': q, 'items': []}
    c = _search.get(q.lower())
    if not c or time.time() - c[0] > 600:
        with ThreadPoolExecutor(4) as ex:
            m = ex.submit(_try, call, 'm', '/movie/lookup', term=q) if has('m') else None
            s = ex.submit(_try, call, 's', '/series/lookup', term=q) if has('s') else None
            pm, ps = (ex.submit(_try, _pt, t, q) if w else None for t, w in (('Movie', m), ('Series', s)))
            m, s, pm, ps = (f.result() if f else None for f in (m, s, pm, ps))
        # a busca do Radarr/Sonarr ignora boa parte dos títulos traduzidos ("Duna" não traz Dune): os primeiros do TMDb em português entram também
        def extra(k, rows, pt):
            got = {str(x.get('tmdbId')) for x in rows or []}
            return [(k, t) for t in list(pt or {})[:6] if t and t not in got]
        def fetch(a):
            k, t = a
            x = _try(call, k, '/movie/lookup/tmdb', tmdbId=t) if k == 'm' else _try(call, k, '/series/lookup', term='tmdb:' + t)
            x = x[0] if isinstance(x, list) and x else x
            return (k, x) if x else None
        with ThreadPoolExecutor(6) as ex: more = [x for x in ex.map(fetch, extra('m', m, pm) + extra('s', s, ps)) if x]
        if m is not None: m = m + [x for k, x in more if k == 'm']
        if s is not None: s = s + [x for k, x in more if k == 's' and x.get('tvdbId') not in {y.get('tvdbId') for y in s}]
        L = []
        for k, rows, pt in (('m', m, pm), ('s', s, ps)):
            for n, x in enumerate(rows or []):
                if not x.get('tmdbId' if k == 'm' else 'tvdbId'): continue
                it = _item(k, x)
                if not it['poster']: continue
                t = (pt or {}).get(str(it['tmdb']))
                it['pt'] = {'title': jf._clean(t['Name']), 'summary': t.get('Overview') or ''} if t else {}
                names = [norm(re.sub(r'\s*\((US|UK)\)$', '', v)) for v in (it['title'], it['orig'], it['pt'].get('title')) if v]
                nq, rt = norm(q), x.get('ratings') or {}
                votes = max([(r or {}).get('votes') or 0 for r in rt.values() if isinstance(r, dict)] + [rt.get('votes') or 0 if k == 's' else 0])
                # nome igual ou que começa igual vem antes; entre iguais, o mais votado (há dezenas de títulos obscuros homônimos)
                it['_o'] = (0 if nq in names else 1 if any(v.startswith(nq) for v in names) else 2, votes < 100, -votes, n)
                L.append(it)
        L.sort(key=lambda i: (i['_o'][0] + 2 * i['_o'][1],) + i['_o'][2:])
        # votos de filme (IMDb) e de série (TheTVDB) não se comparam: intercala os dois tipos, o mais novo primeiro
        pos = {}
        for i in L:
            g = (i['_o'][0] + 2 * i['_o'][1], i['type']); pos[g] = pos.get(g, 0) + 1; i['_p'] = (g[0], pos[g], -i['year'])
        L.sort(key=lambda i: i['_p'])
        for i in L: del i['_o'], i['_p']
        c = (time.time(), L[:30])
        if m is not None or s is not None:
            if len(_search) > 200: _search.clear()
            _search[q.lower()] = c
    lib = _try(_library) or {}
    shows = {x['key']: x for x in (_try(jf.library) or {}).get('shows', [])}
    asked = {r['key'] for r in DB['req']}
    out = []
    for i in c[1]:
        iid = lib.get(i['key']) or (i['type'] == 'show' and i['tmdb'] and lib.get(f"t:{i['tmdb']}"))
        if iid and i['key'] not in asked:
            # filme que já está na biblioteca não aparece; série só se existe temporada que falta
            if i['type'] == 'movie' or len(i['seasons']) <= (shows.get(iid, {}).get('seasons') or 0): continue
            i = dict(i, more=True)
        out.append(i)
    return {'q': q, 'items': out[:24]}


def info(key):
    """Ficha do título na hora de abrir: texto em português e episódios que já existem por temporada."""
    if not re.fullmatch(KEY_RE, key or ''): return None
    x = _find(key)
    it = _item(key[0], x)
    t = (_try(_pt, 'Movie' if key[0] == 'm' else 'Series', '', it['tmdb']) or {}).get(str(it['tmdb'])) if it['tmdb'] else None
    it['pt'] = {'title': jf._clean(t['Name']), 'summary': t.get('Overview') or ''} if t else {}
    lib = _try(_library) or {}
    iid = lib.get(key) or (key[0] == 's' and lib.get(f"t:{it['tmdb']}"))
    it['have'] = {}
    if iid and key[0] == 's':
        it['have'] = {str(s['n']): s['leaves'] for s in (_try(jf.show, iid) or {}).get('seasons', [])}
    return it


def _find(key):
    k, n = key.split(':')
    if k == 'm':
        x = call('m', '/movie/lookup/tmdb', tmdbId=n)
        return x[0] if isinstance(x, list) else x
    return next(x for x in call('s', '/series/lookup', term='tvdb:' + n) if str(x['tvdbId']) == n)


# ---------------- pedido ----------------
def request(j):
    """Grava o pedido e responde na hora; o Radarr/Sonarr é acionado em segundo plano."""
    key, q = j.get('key') or '', j.get('q') or ''
    if not re.fullmatch(KEY_RE, key) or q not in ('', '1080', '2160', 'any') or not on() or not has(key[0]): return {'ok': False}
    seasons = sorted({int(n) for n in j.get('seasons') or [] if 0 < int(n) < 1000})
    if key[0] == 's' and not seasons: return {'ok': False}
    r = root(key[0]); need = max(DB['set']['capm' if key[0] == 'm' else 'caps'] or 50, 20)
    if (r.get('freeSpace') or 0) < need * 1e9: return {'ok': False, 'why': 'space', 'free': r.get('freeSpace') or 0}
    with _lock:
        old = next((x for x in DB['req'] if x['key'] == key), None)
        if old and old.get('busy') and time.time() - old['t'] < 120: return {'ok': True, 'dup': True}   # OK apertado duas vezes
        d = old or {'key': key, 'created': False}
        d.update({f: str(j.get(f) or '')[:300] for f in ('title', 'pttitle')}, year=int(j.get('year') or 0),
                 poster=j['poster'] if re.match(r'https://(image\.tmdb\.org|artworks\.thetvdb\.com)/', j.get('poster') or '') else '',
                 q=q, t=int(time.time()), busy=True, err='', cmds=[], done=0, ready=0, jf='')
        if key[0] == 's': d['seasons'] = sorted(set(d.get('seasons') or []) | set(seasons))
        DB['req'] = [d] + [x for x in DB['req'] if x['key'] != key]
        _save()
    threading.Thread(target=_run, args=(d, seasons), daemon=True).start()
    return {'ok': True}


def _run(d, seasons):
    try:
        k = d['key'][0]
        pid, x = profile(k, d['q']), _find(d['key'])
        (_movie if k == 'm' else _show)(d, x, pid, seasons)
    except urllib.error.HTTPError as e:
        d['err'] = f'HTTP {e.code}'; print('arr pedido', d['key'], e.code, e.read()[:400], flush=True)
    except Exception as e:
        d['err'] = type(e).__name__; print('arr pedido', d['key'], repr(e)[:300], flush=True)
    d['busy'] = False; _stat['t'] = 0
    _save()
    print('arr pedido', d['key'], d['title'], seasons or '', d['q'] or 'padrao', d['err'] or 'ok', flush=True)


def _place(k, x):
    """Pasta do título novo. O id no nome ("Tron (1982) [tmdbid-97]") impede o Jellyfin de confundir com um homônimo do mesmo ano."""
    r = root(k)['path'].rstrip('/\\')
    if k == 'm' and not x.get('folder'):   # /movie/lookup/tmdb não traz 'folder'; a busca por termo traz
        x['folder'] = next((y.get('folder') for y in _try(call, 'm', '/movie/lookup', term=f"tmdb:{x['tmdbId']}") or [] if y.get('tmdbId') == x['tmdbId']), None)
    if x.get('folder'): x['path'] = f"{r}{chr(92) if chr(92) in r else '/'}{x['folder']} [{'tmdbid' if k == 'm' else 'tvdbid'}-{x['tmdbId' if k == 'm' else 'tvdbId']}]"
    x['rootFolderPath'] = r


def _movie(d, x, pid, _):
    if x.get('id'):
        m = call('m', f"/movie/{x['id']}")
        m.update(monitored=True, qualityProfileId=pid)
        call('m', f"/movie/{x['id']}", m, 'PUT')
    else:
        _place('m', x)
        x.update(monitored=True, qualityProfileId=pid, minimumAvailability='released', addOptions={'searchForMovie': False})
        x['id'] = call('m', '/movie', x)['id']; d['created'] = True
    d['id'] = x['id']; _save()
    d['cmds'] = [call('m', '/command', {'name': 'MoviesSearch', 'movieIds': [x['id']]})['id']]


def _show(d, x, pid, seasons):
    if x.get('id'):
        s = call('s', f"/series/{x['id']}")
        for y in s['seasons']: y['monitored'] = y['monitored'] or y['seasonNumber'] in seasons
        s.update(monitored=True, qualityProfileId=pid)
        call('s', f"/series/{x['id']}", s, 'PUT')
    else:
        for y in x['seasons']: y['monitored'] = y['seasonNumber'] in seasons
        _place('s', x)
        x.update(monitored=True, qualityProfileId=pid, seasonFolder=True, monitorNewItems='none',
                 addOptions={'ignoreEpisodesWithFiles': False, 'searchForMissingEpisodes': False})
        x['id'] = call('s', '/series', x)['id']; d['created'] = True
    d['id'] = x['id']; _save()
    eps = []
    for _ in range(45):   # série nova: o Sonarr leva alguns segundos pra criar a lista de episódios
        eps = [e for e in call('s', '/episode', seriesId=x['id']) if e['seasonNumber'] in seasons]
        if eps: break
        time.sleep(2)
    if not eps: raise RuntimeError('sem episódios')
    miss = [e['id'] for e in eps if not e['hasFile']]
    if miss: call('s', '/episode/monitor', {'episodeIds': miss, 'monitored': True}, 'PUT')
    d['cmds'] = [call('s', '/command', {'name': 'SeasonSearch', 'seriesId': x['id'], 'seasonNumber': n})['id']
                 for n in seasons if any(e['seasonNumber'] == n and not e['hasFile'] for e in eps)]


def _queue(k, d):
    f = 'movieId' if k == 'm' else 'seriesId'
    return [r for r in call(k, '/queue', pageSize=500, **({'includeUnknownMovieItems': 'false'} if k == 'm' else {})).get('records', [])
            if r.get(f) == d.get('id') and (k == 'm' or r.get('seasonNumber') in d['seasons'])]


def cancel(key):
    """Tira da fila de download e para de procurar. O que já foi baixado fica; título que o pedido criou e não tem arquivo sai."""
    with _lock: d = next((x for x in DB['req'] if x['key'] == key), None)
    if not d or d.get('busy'): return {'ok': False}
    k = key[0]
    if d.get('id'):
        try:
            for i in {r.get('downloadId') or r['id']: r['id'] for r in _queue(k, d)}.values():
                call(k, f'/queue/{i}', method='DELETE', removeFromClient='true', blocklist='false')
            x = call(k, f"/{'movie' if k == 'm' else 'series'}/{d['id']}")
            got = x.get('hasFile') if k == 'm' else (x.get('statistics') or {}).get('episodeFileCount')
            if d.get('created') and not got:
                call(k, f"/{'movie' if k == 'm' else 'series'}/{d['id']}", method='DELETE', deleteFiles='false')
            elif k == 'm': call('m', f"/movie/{d['id']}", dict(x, monitored=False), 'PUT')
            else:
                for y in x['seasons']: y['monitored'] = y['monitored'] and y['seasonNumber'] not in d['seasons']
                call('s', f"/series/{d['id']}", x, 'PUT')
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
    with _lock: DB['req'] = [x for x in DB['req'] if x['key'] != key]
    _stat['t'] = 0; _save()
    return {'ok': True}


# ---------------- andamento ----------------
def _searching(k, d):
    """A busca no indexador ainda roda? Depois dela, 75 s de folga: a fila do Radarr/Sonarr demora a mostrar o que entrou."""
    if d.get('done'): return time.time() - d['done'] < 75
    for c in d.get('cmds') or []:
        try:
            if call(k, f'/command/{c}')['status'] in ('queued', 'started'): return True
        except urllib.error.HTTPError as e:
            if e.code != 404: raise   # 404 = comando antigo, já descartado
    d['done'] = int(time.time()); _save()
    return True


def _identify(d):
    """O arquivo chegou, mas o Jellyfin não tem esse id: ou ainda não indexou, ou achou que é outro título. Acha pela pasta e corrige."""
    k, n = d['key'].split(':')
    p = call(k, f"/{'movie' if k == 'm' else 'series'}/{d['id']}")['path'].rstrip('/')
    it = [m for m in jf._items(IncludeItemTypes='Movie' if k == 'm' else 'Series', Fields='Path,ProviderIds') if f"/{p.split('/')[-1]}/" in (m.get('Path') or '') + '/']
    if len(it) != 1: return
    print('arr: Jellyfin identificou errado', d['title'], it[0].get('ProviderIds'), flush=True)
    jf.call(f"/Items/RemoteSearch/Apply/{it[0]['Id']}", {'Name': d['title'], 'ProductionYear': d.get('year'), 'ProviderIds': {'Tmdb' if k == 'm' else 'Tvdb': n}}, timeout=90, replaceAllImages='true')


def _state(d):
    k = d['key'][0]
    v = {'state': 'search'}
    if d.get('ready'): v = {'state': 'ready'}
    elif d.get('err'): return {'state': 'error', 'why': d['err']}
    elif d.get('busy') or not d.get('id'): return v
    else:
        if k == 'm':
            m = call('m', f"/movie/{d['id']}")
            have, want, out = int(m['hasFile']), 1, m.get('isAvailable')
        else:
            now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            eps = [e for e in call('s', '/episode', seriesId=d['id']) if e['seasonNumber'] in d['seasons']]
            aired = [e for e in eps if (e.get('airDateUtc') or '9') < now]
            have, want, out = sum(e['hasFile'] for e in eps), len(aired), bool(aired)
            v.update(have=have, want=want)
        Q = {r.get('downloadId') or r['id']: r for r in _queue(k, d)}.values()   # pacote de temporada repete a linha por episódio
        if Q:
            size = sum(r.get('size') or 0 for r in Q); left = sum(r.get('sizeleft') or 0 for r in Q)
            bad = [r for r in Q if r.get('trackedDownloadState') in ('importBlocked', 'failed', 'failedPending') or r.get('trackedDownloadStatus') == 'error']
            v.update(state='down', pct=int(100 * (size - left) / size) if size else 0, gb=round(size / 1e9, 1), eta=max((r.get('timeleft') or '' for r in Q), default=''))
            if bad and len(bad) == len(Q): v['state'] = 'stuck'
            elif size and not left: v['state'] = 'import'
        elif want and have >= want: d['ready'] = int(time.time()); _save(); v['state'] = 'ready'
        elif _searching(k, d): pass
        elif not out: v['state'] = 'soon'
        else: v['state'] = 'part' if have else 'none'
    if v['state'] in ('ready', 'part') and not d.get('jf'):
        d['jf'] = _library(fresh=True).get(d['key']) or ''
        if d['jf']: jf.invalidate(); _save(); threading.Thread(target=lambda: _try(en.sync), daemon=True).start()   # já entra com o inglês pronto
        elif d.get('ready') and not d.get('idn') and time.time() - d['ready'] > 120:
            d['idn'] = 1; _save(); threading.Thread(target=lambda: _try(_identify, d), daemon=True).start()
    return v


_stat = {'t': 0, 'v': []}
def state():
    """Ajustes, espaço livre e pedidos com o andamento de cada um."""
    with _lock:
        if time.time() - _stat['t'] > 3:
            now = time.time()
            keep = [d for d in DB['req'] if not (d.get('ready') and now - d['ready'] > READY_DAYS * 86400)]
            if len(keep) != len(DB['req']): DB['req'] = keep; _save()
            rows = []
            for d in keep:
                try: s = _state(d)
                except urllib.error.HTTPError as e: s = {'state': 'error', 'why': 'removed' if e.code == 404 else f'HTTP {e.code}'}
                except Exception as e: s = {'state': 'error', 'why': type(e).__name__}
                rows.append(dict({f: d.get(f) for f in ('key', 'title', 'pttitle', 'year', 'poster', 'seasons', 'q', 'jf')},
                                 src='req', type='movie' if d['key'][0] == 'm' else 'show', **s))
            _stat.update(t=now, v=rows)
        return {'set': DB['set'], 'req': _stat['v']}


def options():
    """O que a tela de ajustes precisa: valores possíveis e espaço livre."""
    v = {'set': DB['set'], 'opt': OPT, 'free': {}}
    for k in 'ms':
        if not has(k): continue
        v['free'][k] = (_try(root, k) or {}).get('freeSpace') or 0
    return v


def setting(j):
    f, v = j.get('k'), j.get('v')
    if f not in OPT or v not in OPT[f]: return {'ok': False}
    with _lock: DB['set'][f] = v; _save()
    return {'ok': True, 'set': DB['set']}


# ---------------- rotas ----------------
def handle(p, q):
    a = lambda n: (q.get(n) or [''])[0]
    return {'/api/arr/search': lambda: search(a('q')), '/api/arr/info': lambda: info(a('key')),
            '/api/arr/state': state, '/api/arr/options': options}.get(p, lambda: None)()

def cmd(p, j):
    return {'/api/arr/request': lambda: request(j), '/api/arr/cancel': lambda: cancel(j.get('key') or ''),
            '/api/arr/set': lambda: setting(j)}.get(p, lambda: None)()
