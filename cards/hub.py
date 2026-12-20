# Central Skippy (/hub): YouTube da conta do dono da casa (a biblioteca de filmes e séries vem do Jellyfin, jf.py).
# YouTube pelo yt-dlp com cookies da conta (a API oficial do Google não entrega o "Assistir mais tarde"):
# arquivo em /data/yt-cookies.txt.
import json, os, re, threading, time, urllib.error, urllib.parse, urllib.request

YT_COOKIES = os.environ.get('YT_COOKIES', '/data/yt-cookies.txt')
YT_EVERY = 15 * 60          # refresh do YouTube em segundo plano
YT_N = 40                   # itens por fileira

_lock = threading.Lock()
_yt = {'t': 0, 'v': {'ok': None, 'msg': 'carregando', 'rows': [], 'at': 0}}
_ytpl = {}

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

# ---------------- busca no YouTube (13/12/2026) ----------------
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
