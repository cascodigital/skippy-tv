# Central Skippy (/hub): biblioteca do Plex + YouTube da conta do André + Globo ao vivo numa tela só.
# Plex pela API local (token só no servidor; imagens pelo proxy /plex/img). YouTube pelo yt-dlp com cookies da
# conta (a API oficial do Google não entrega o "Assistir mais tarde"): arquivo em /data/yt-cookies.txt.
import json, os, re, threading, time, urllib.error, urllib.parse, urllib.request

YT_COOKIES = os.environ.get('YT_COOKIES', '/data/yt-cookies.txt')
PLEX_MID = os.environ.get('PLEX_MID', '')
YT_EVERY = 15 * 60          # refresh do YouTube em segundo plano
YT_N = 40                   # itens por fileira

_lock = threading.Lock()
_plex = {'t': 0, 'v': None}
_shows = {}
_yt = {'t': 0, 'v': {'ok': None, 'msg': 'carregando', 'rows': [], 'at': 0}}
_ytpl = {}

def _get(base, token, path, **q):
    q['X-Plex-Token'] = token
    req = urllib.request.Request(f'{base}{path}?{urllib.parse.urlencode(q)}', headers={'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())['MediaContainer']

def img(path, w, h):
    return f'/plex/img?{urllib.parse.urlencode({"u": path, "w": w, "h": h})}' if path else ''

def _images(m):
    return {i.get('type'): i.get('url') for i in m.get('Image') or []}

def _clean(t):
    return re.sub(r'\s*\(\d{4}\)$', '', t or '')

def _meta(m):
    """Item da biblioteca (filme, série, episódio) no formato da Central."""
    t = m['type']; ep = t == 'episode'; im = _images(m)
    off, dur = m.get('viewOffset') or 0, m.get('duration') or 0
    genres = [g['tag'] for g in m.get('Genre') or []][:3]
    it = {
        'src': 'plex', 'type': t, 'key': m['ratingKey'],
        'title': _clean(m.get('grandparentTitle') if ep else m.get('title')),
        'year': m.get('year'), 'genres': genres, 'summary': m.get('summary') or '',
        'rating': m.get('audienceRating') or m.get('rating'), 'cr': m.get('contentRating'),
        'dur': int(dur / 60000) if dur else None,
        'prog': round(off / dur, 3) if off and dur else 0,
        'left': int((dur - off) / 60000) if off and dur else None,
        'off': int(off / 1000) if off else 0,   # segundos, pro play direto retomar (offset= do deep link)
        'watched': bool(m.get('viewCount')) and not off,
        'added': m.get('addedAt') or 0, 'last': m.get('lastViewedAt') or 0,
        'poster': img(m.get('grandparentThumb') if ep else (m.get('thumb') or m.get('parentThumb')), 240, 360),
        'art': img(m.get('grandparentArt') if ep else m.get('art'), 1280, 720),
        'logo': '', 'slug': m.get('grandparentSlug') if ep else m.get('slug'),
    }
    if not ep and im.get('clearLogo'): it['logo'] = img(im['clearLogo'], 800, 300)
    if t == 'show':
        it['leaves'], it['seen'] = m.get('leafCount') or 0, m.get('viewedLeafCount') or 0
        it['seasons'] = m.get('childCount') or 0
        it['watched'] = it['leaves'] > 0 and it['seen'] >= it['leaves']
    if ep:
        it.update(show=m.get('grandparentRatingKey'), skey=m.get('parentRatingKey'), season=m.get('parentIndex'), episode=m.get('index'),
                  eptitle=m.get('title') or '', thumb=img(m.get('thumb'), 480, 270),
                  epsummary=m.get('summary') or '', aired=m.get('originallyAvailableAt'))
    it['open'] = link(it)
    return it

def link(it):
    """Link que o app do Plex entende e que abre o item exato (watch.plex.tv). Sem slug: só o app."""
    if it['type'] == 'episode' and PLEX_MID and it.get('show') and it.get('skey'):
        # mesma rota interna dos filmes: episódio NA BIBLIOTECA, foco no episódio, 1 OK toca (o watch.plex.tv abria o Discover)
        return (f"plex://libraries/{PLEX_MID}/show/{it.get('slug') or 'x'}/{it['show']}"
                f"/s/{it.get('season') or 1}/{it['skey']}/e/{it.get('episode') or 1}/{it['key']}")
    if it['type'] == 'episode' and it.get('slug'):
        return f"https://watch.plex.tv/show/{it['slug']}/season/{it.get('season') or 1}/episode/{it.get('episode') or 1}"
    if it['type'] == 'movie' and PLEX_MID:
        # rota interna do app novo do Plex (tv.plex.app, achada no bundle 2026.24): abre o filme NA BIBLIOTECA, com
        # "Assistir" em foco (+1 OK toca). O watch.plex.tv/movie/<slug> abre a página Discover ("Onde assistir", sem play).
        # Slug é só enfeite na rota (medido com "x"); `?autoplay=1` com o app frio cai no paywall "Remote Watch Pass".
        return f"plex://libraries/{PLEX_MID}/movie/{it.get('slug') or 'x'}/{it['key']}"
    if it['type'] == 'movie' and it.get('slug'):
        return f"https://watch.plex.tv/movie/{it['slug']}"
    if it['type'] == 'show' and it.get('slug'):
        return f"https://watch.plex.tv/show/{it['slug']}"
    return ''

def plex(base, token):
    with _lock:
        if _plex['v'] and time.time() - _plex['t'] < 90:
            return _plex['v']
    secs = _get(base, token, '/library/sections').get('Directory', [])
    movies, shows = [], []
    for s in secs:
        rows = _get(base, token, f"/library/sections/{s['key']}/all", includeGuids=0).get('Metadata', [])
        if s['type'] == 'movie': movies += [_meta(m) for m in rows]
        elif s['type'] == 'show': shows += [_meta(m) for m in rows]
    cw = [_meta(m) for m in _get(base, token, '/hubs/continueWatching/items').get('Metadata', [])]
    recent = []
    for m in _get(base, token, '/library/recentlyAdded', **{'X-Plex-Container-Start': 0, 'X-Plex-Container-Size': 30}).get('Metadata', []):
        if m['type'] in ('season', 'episode'):   # temporada/episódio novo vira a série
            k = m.get('parentRatingKey') if m['type'] == 'season' else m.get('grandparentRatingKey')
            s = next((x for x in shows if x['key'] == k), None)
            if s and all(r['key'] != s['key'] for r in recent):
                recent.append(dict(s, badge=(m.get('title') or '').replace('Season', 'Temporada') if m['type'] == 'season' else 'Episódio novo'))
        elif m['type'] == 'movie':
            mv = next((x for x in movies if x['key'] == m['ratingKey']), None)
            if mv and all(r['key'] != mv['key'] for r in recent): recent.append(dict(mv, badge='Filme novo'))
    v = {'movies': movies, 'shows': shows, 'cont': cw, 'recent': recent[:20], 'at': int(time.time())}
    with _lock: _plex.update(t=time.time(), v=v)
    return v

def show(base, token, key):
    if not re.fullmatch(r'\d+', key or ''): return None
    c = _shows.get(key)
    if c and time.time() - c[0] < 60: return c[1]
    m = _get(base, token, f'/library/metadata/{key}').get('Metadata', [{}])[0]
    s = _meta(m)
    seasons = [{'key': x['ratingKey'], 'n': x.get('index'), 'title': (x.get('title') or '').replace('Season', 'Temporada'),
                'poster': img(x.get('thumb'), 240, 360), 'leaves': x.get('leafCount') or 0, 'seen': x.get('viewedLeafCount') or 0}
               for x in _get(base, token, f'/library/metadata/{key}/children').get('Metadata', []) if x.get('type') == 'season']
    eps = [_meta(e) for e in _get(base, token, f'/library/metadata/{key}/allLeaves').get('Metadata', [])]
    # próximo a ver: o que está pela metade, senão o primeiro não visto depois do último visto
    nxt = next((e for e in eps if e['prog']), None)
    if not nxt:
        last = max((i for i, e in enumerate(eps) if e['watched']), default=-1)
        nxt = next((e for e in eps[last + 1:] if not e['watched']), eps[0] if eps else None)
    v = {'show': s, 'seasons': seasons, 'eps': eps, 'next': nxt['key'] if nxt else None}
    _shows[key] = (time.time(), v)
    return v

# ---------------- YouTube ----------------
YT_ROWS = [('wl', 'Assistir mais tarde', 'https://www.youtube.com/playlist?list=WL', 'WL'),
           ('subs', 'Novos dos teus canais', 'https://www.youtube.com/feed/subscriptions', None),
           ('hist', 'Histórico', 'https://www.youtube.com/feed/history', None),
           ('liked', 'Curtidos', 'https://www.youtube.com/playlist?list=LL', 'LL'),
           ('recs', 'Recomendados pra ti', 'https://www.youtube.com/', None)]

def _ydl():
    import yt_dlp
    return yt_dlp.YoutubeDL({'cookiefile': YT_COOKIES, 'extract_flat': 'in_playlist', 'playlistend': YT_N, 'quiet': True,
                             'no_warnings': True, 'skip_download': True, 'noprogress': True, 'socket_timeout': 20})

def _dur(s):
    if not s: return ''
    s = int(s); h, m = divmod(s // 60, 60)
    return f'{h}:{m:02d}:{s % 60:02d}' if h else f'{m}:{s % 60:02d}'

def _views(n):
    if not n: return ''
    for d, suf in ((1e9, ' bi'), (1e6, ' mi'), (1e3, ' mil')):
        if n >= d: return f'{n / d:.1f}'.replace('.0', '').replace('.', ',') + suf + ' de visualizações'
    return f'{n} visualizações'

def _vid(e, lst=None):
    vid = e.get('id') or ''
    t = e.get('title') or ''
    if not re.fullmatch(r'[\w-]{11}', vid) or t in ('[Deleted video]', '[Private video]'): return None
    live = e.get('live_status') == 'is_live'
    return {'src': 'yt', 'type': 'video', 'key': vid, 'title': t, 'channel': e.get('channel') or e.get('uploader') or '',
            'dur': _dur(e.get('duration')), 'secs': int(e.get('duration') or 0), 'live': live, 'views': _views(e.get('view_count')),
            'thumb': f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg', 'art': f'https://i.ytimg.com/vi/{vid}/maxresdefault.jpg',
            'open': f'https://www.youtube.com/watch?v={vid}' + (f'&list={lst}' if lst else '')}

def _yt_fetch():
    if not os.path.exists(YT_COOKIES):
        return {'ok': False, 'msg': 'sem cookies do YouTube no servidor', 'rows': [], 'at': int(time.time())}
    rows, errs = [], []
    with _ydl() as y:
        for rid, title, url, lst in YT_ROWS:
            try:
                info = y.extract_info(url, download=False)
                items = [v for v in (_vid(e, lst) for e in info.get('entries') or []) if v]
                if items: rows.append({'id': rid, 'title': title, 'items': items[:YT_N], 'list': lst})
            except Exception as e:
                errs.append(f'{rid}: {str(e)[:120]}'); print('yt', rid, e, flush=True)
        try:   # playlists da conta (as do sistema, WL e LL, já viraram fileira)
            pls = [e for e in (y.extract_info('https://www.youtube.com/feed/playlists', download=False).get('entries') or [])
                   if e.get('id') not in ('WL', 'LL')][:10]
            for p in pls:
                try:
                    info = y.extract_info(f"https://www.youtube.com/playlist?list={p['id']}", download=False)
                    items = [v for v in (_vid(e, p['id']) for e in info.get('entries') or []) if v]
                    if items: rows.append({'id': 'pl-' + p['id'], 'title': p.get('title') or 'Playlist', 'items': items, 'list': p['id'], 'pl': True})
                except Exception as e: print('yt pl', p.get('id'), e, flush=True)
        except Exception as e: errs.append(f'playlists: {str(e)[:120]}'); print('yt playlists', e, flush=True)
    # posição salva de cada vídeo (17/12/2026): barra de progresso no card e fileira "Continuar no YouTube".
    # Sai do watchEndpoint.startTimeSeconds das páginas de histórico e Assistir mais tarde (o yt-dlp não traz).
    pos = {}
    for u in ('https://www.youtube.com/playlist?list=WL', 'https://www.youtube.com/feed/history'):
        try: pos.update(_positions(y_open(u)))
        except Exception as e: print('yt posições', u[24:], e, flush=True)
    for r in rows:
        for it in r['items']:
            t = pos.get(it['key'], 0)
            if t > 5 and it['secs'] and t < it['secs'] * 0.95:
                it['off'], it['prog'] = t, round(t / it['secs'], 3)
    hist = next((r for r in rows if r['id'] == 'hist'), None)
    cont = [it for it in (hist['items'] if hist else []) if it.get('prog')][:20]
    if cont: rows.insert(0, {'id': 'cont', 'title': 'Continuar no YouTube', 'items': cont, 'list': None})
    # deslogado: o YouTube devolve feed de inscrições/histórico vazio ou com erro de login
    ok = any(r['id'] in ('wl', 'subs', 'hist') for r in rows)
    return {'ok': ok, 'msg': '' if ok else ('YouTube deslogado: ' + '; '.join(errs)[:300] if errs else 'YouTube deslogado'),
            'rows': rows, 'at': int(time.time())}

def y_open(u):
    import yt_dlp
    with yt_dlp.YoutubeDL({'cookiefile': YT_COOKIES, 'quiet': True, 'socket_timeout': 15}) as y:
        return y.urlopen(u).read().decode('utf-8', 'ignore')

def _positions(h):
    out = {}
    for m in re.finditer(r'"watchEndpoint":\{"videoId":"([\w-]{11})"[^{}]{0,300}?"startTimeSeconds":(\d+)', h):
        out.setdefault(m.group(1), int(m.group(2)))
    return out

def yt_refresh_loop():
    while True:
        t0 = time.time()
        try:
            v = _yt_fetch()
            with _lock:
                if v['ok'] or not _yt['v'].get('ok'): _yt['v'] = v   # falha passageira não apaga o que já estava bom
                else: _yt['v'] = dict(_yt['v'], stale=True, msg=v['msg'])
                _yt['t'] = time.time()
            print(f"yt refresh ok={v['ok']} fileiras={len(v['rows'])} em {time.time() - t0:.1f}s", flush=True)
            n = _pubfill([it['key'] for r in v['rows'] for it in r['items']])
            if n: print(f'yt datas: {n} vídeos novos em {time.time() - t0:.1f}s', flush=True)
        except Exception as e:
            print('yt refresh', e, flush=True)
        time.sleep(YT_EVERY)

# data de publicação: o modo rápido do yt-dlp não traz; sai da página do vídeo ("uploadDate"), ~1 s cada, em paralelo,
# e fica num cache em disco (data de vídeo não muda)
YT_DATES = os.environ.get('YT_DATES', '/data/yt-dates.json')
try: _dates = json.load(open(YT_DATES))
except Exception: _dates = {}
_dlock = threading.Lock()

def _pub1(vid):
    try:
        req = urllib.request.Request(f'https://www.youtube.com/watch?v={vid}', headers={'Accept-Language': 'pt-BR', 'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as r: html = r.read(2_500_000).decode('utf-8', 'ignore')
        m = re.search(r'"(?:publishDate|uploadDate)":"(\d{4}-\d{2}-\d{2})', html)
        return vid, m.group(1) if m else ''
    except Exception:
        return vid, None   # rede: tenta de novo na próxima volta

def _pubfill(ids, cap=400):
    from concurrent.futures import ThreadPoolExecutor
    miss = [v for v in dict.fromkeys(ids) if v not in _dates][:cap]
    if not miss: return 0
    with ThreadPoolExecutor(12) as ex:
        for vid, d in ex.map(_pub1, miss):
            if d is not None:
                with _dlock: _dates[vid] = d
    with _dlock:
        tmp = YT_DATES + '.tmp'; json.dump(_dates, open(tmp, 'w')); os.replace(tmp, YT_DATES)
    return len(miss)

def _withpub(items):
    return [dict(it, pub=_dates.get(it['key']) or '') if it.get('src') == 'yt' else it for it in items]

def yt():
    with _lock: v = _yt['v']
    return dict(v, rows=[dict(r, items=_withpub(r['items'])) for r in v.get('rows', [])])

# posição salva do vídeo (17/12/2026): o deep link do YouTube da TV sempre abre do zero; a página de histórico (e a da
# playlist) traz o ponto exato em watchEndpoint.startTimeSeconds. Buscado NO CLIQUE (a fileira tem até 15 min de atraso).
_pos = {}
def yt_pos(vid, lst=None):
    if not re.fullmatch(r'[\w-]{11}', vid or ''): return {'t': 0}
    c = _pos.get(vid)
    if c and time.time() - c[0] < 15: return {'t': c[1]}
    urls = ['https://www.youtube.com/feed/history']
    if lst and re.fullmatch(r'[\w-]{2,64}', lst): urls.append(f'https://www.youtube.com/playlist?list={lst}')
    import yt_dlp
    from concurrent.futures import ThreadPoolExecutor
    def get(u):
        try:
            with yt_dlp.YoutubeDL({'cookiefile': YT_COOKIES, 'quiet': True, 'socket_timeout': 6}) as y:
                h = y.urlopen(u).read().decode('utf-8', 'ignore')
            m = re.search(r'"watchEndpoint":\{"videoId":"' + re.escape(vid) + r'"[^{}]{0,300}?"startTimeSeconds":(\d+)', h)
            return int(m.group(1)) if m else None
        except Exception as e:
            print('yt pos', u[24:50], e, flush=True); return None
    with ThreadPoolExecutor(2) as ex: r = [x for x in ex.map(get, urls) if x is not None]
    t = r[0] if r else 0
    _pos[vid] = (time.time(), t)
    return {'t': t}

def start():
    threading.Thread(target=yt_refresh_loop, daemon=True).start()

# ---------------- busca no YouTube, trailer, marcar visto (13/12/2026) ----------------
_search = {}
def yt_search(q):
    q = (q or '').strip()[:80]
    if len(q) < 2: return {'q': q, 'items': []}
    c = _search.get(q.lower())
    if c and time.time() - c[0] < 600: return dict(c[1], items=_withpub(c[1]['items']))
    import yt_dlp
    with yt_dlp.YoutubeDL({'extract_flat': 'in_playlist', 'quiet': True, 'no_warnings': True, 'skip_download': True,
                           'socket_timeout': 20, 'cookiefile': YT_COOKIES if os.path.exists(YT_COOKIES) else None}) as y:
        info = y.extract_info(f'ytsearch24:{q}', download=False)
    items = [x for x in (_vid(e) for e in info.get('entries') or []) if x]
    threading.Thread(target=_pubfill, args=([x['key'] for x in items],), kwargs={'cap': 24}, daemon=True).start()   # datas chegam na próxima busca/abertura, sem atrasar a resposta
    v = {'q': q, 'items': _withpub(items)}
    _search[q.lower()] = (time.time(), v)
    if len(_search) > 200: _search.clear()
    return v

_trailer = {}
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def trailer(base, token, key):
    """Trailer do filme/série: extras do servidor de metadados do Plex (os filmes locais não têm). Devolve a URL final
    do MP4 (CDN pública assinada, sem token), pra o WebView tocar direto."""
    if not re.fullmatch(r'\d+', key or ''): return {'url': None}
    c = _trailer.get(key)
    if c and time.time() - c[0] < 12 * 3600: return c[1]
    v = {'url': None}
    try:
        m = _get(base, token, f'/library/metadata/{key}').get('Metadata', [{}])[0]
        g = m.get('guid') or ''
        if m.get('type') == 'episode': g = ''
        if g.startswith('plex://'):
            gid = g.rsplit('/', 1)[-1]
            req = urllib.request.Request(f'https://metadata.provider.plex.tv/library/metadata/{gid}/extras?X-Plex-Token={token}', headers={'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=12) as r:
                ex = json.loads(r.read())['MediaContainer'].get('Metadata', [])
            tr = [x for x in ex if x.get('subtype') == 'trailer'] or [x for x in ex if x.get('subtype') == 'teaser']
            if tr:
                parts = [(md.get('videoResolution'), p['key']) for md in tr[0].get('Media', []) for p in md.get('Part', []) if p.get('key')]
                part = next((k for res, k in parts if res == '720'), parts[0][1] if parts else None)
                if part:
                    op = urllib.request.build_opener(_NoRedirect)
                    try:
                        op.open(f'https://metadata.provider.plex.tv{part}?X-Plex-Token={token}', timeout=12)
                    except urllib.error.HTTPError as e:
                        if e.code in (301, 302, 303, 307, 308) and e.headers.get('Location', '').startswith('https://'):
                            v = {'url': e.headers['Location'], 'title': tr[0].get('title')}
    except Exception as e:
        print('trailer', key, e, flush=True)
    _trailer[key] = (time.time(), v)
    return v

def mark(base, token, key, watched):
    if not re.fullmatch(r'\d+', str(key or '')): return False
    path = '/:/scrobble' if watched else '/:/unscrobble'
    q = urllib.parse.urlencode({'key': key, 'identifier': 'com.plexapp.plugins.library', 'X-Plex-Token': token})
    with urllib.request.urlopen(f'{base}{path}?{q}', timeout=12) as r: ok = r.status == 200
    with _lock: _plex['t'] = 0
    _shows.clear()
    return ok
