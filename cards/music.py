# Aba MÚSICA da Central: o Music Assistant entrega playlists, curtidas e busca, e toca; a tela "tocando agora" é o groupie
# (github.com/cascodigital/groupie), servido daqui pra ficar na mesma origem da Central.
# O token do Music Assistant fica no servidor: a página só manda os comandos da lista CMDS.
import concurrent.futures, hashlib, json, os, re, threading, time, urllib.error, urllib.parse, urllib.request

MA = os.environ.get('MA_URL', '').rstrip('/')
TOK = os.environ.get('MA_TOKEN', '')
WS = os.environ.get('MA_SENDSPIN', '') or (f'ws://{urllib.parse.urlsplit(MA).hostname}:8927/sendspin' if MA else '')
GROUPIE = os.environ.get('GROUPIE_URL', '').rstrip('/')          # servidor do groupie (companion/npserver.py)
GROUPIE_USER = os.environ.get('GROUPIE_USER', '')                # usuário do ListenBrainz do mosaico
HIDE = {x.strip() for x in os.environ.get('MA_HIDE_PLAYERS', '').split(',') if x.strip()}   # players que não aparecem em "tocar em"

AUTO = ('Music Assistant', 'YouTube Music')   # donos das playlists automáticas

def on(): return bool(MA and TOK)

def cfg(node):
    if not on(): return None
    return {'ws': WS, 'groupie': bool(GROUPIE), 'user': GROUPIE_USER, 'name': 'Skippy TV' + (f' ({node})' if node else '')}

def api(cmd, _t=15, **args):
    r = urllib.request.Request(MA + '/api', data=json.dumps({'message_id': '1', 'command': cmd, 'args': args}).encode(),
                               headers={'Authorization': 'Bearer ' + TOK, 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(r, timeout=_t) as f: v = json.loads(f.read() or b'null')
    if isinstance(v, dict) and v.get('error_code') is not None: raise RuntimeError(f"{cmd}: {v.get('details')}")
    return v

def _img(x, size=360):
    im = x.get('image') or next((i for i in (x.get('metadata') or {}).get('images') or [] if i.get('type') == 'thumb'), None)
    if not im: im = (x.get('album') or {}).get('image')
    if not im: return ''
    p = im.get('path') or ''
    if im.get('remotely_accessible') and p.startswith('http'):
        if 'googleusercontent.com' in p:   # capa do YouTube Music: pede só o tamanho do card
            p = re.sub(r'=(w\d+-h\d+|s\d+)', f'=w{size}-h{size}', p)
        return p
    return f"{MA}/imageproxy/{im['proxy_id']}?size=512&fmt=jpg" if im.get('proxy_id') else ''

def _bd(x):   # fundo da Central: a mesma capa em 16 px, esticada vira um borrão de cor sem gastar filtro na placa da TV
    u = _img(x, 16)
    return u if '=w16-h16' in u else ''

def _dur(s):
    s = int(s or 0)
    return f'{s // 60}:{s % 60:02d}' if s else ''

def item(x):
    t = x.get('media_type')
    if t not in ('playlist', 'track', 'album', 'artist', 'radio') or not x.get('uri'): return None
    ar = ', '.join(a['name'] for a in x.get('artists') or [] if a.get('name'))
    name = re.sub(r'\s*\(YouTube Music\)$', '', x.get('name') or '')
    return {'src': 'ma', 'type': t, 'key': x['uri'], 'title': name, 'channel': ar or (x.get('owner') or '' if t == 'playlist' else ''),
            'main': name if t == 'artist' else next((a['name'] for a in x.get('artists') or [] if a.get('name')), ''),
            'album': (x.get('album') or {}).get('name') or '', 'dur': _dur(x.get('duration')), 'img': _img(x), 'art': _img(x, 600), 'bd': _bd(x), 'liked': bool(x.get('favorite'))}

def items(L):
    seen, out = set(), []
    for x in L or []:
        i = item(x)
        if i and i['key'] not in seen: seen.add(i['key']); out.append(i)
    return out

# ---------------- fileiras ----------------
_lock = threading.Lock()
_home = {'t': 0, 'v': None, 'busy': False}
def _rec(suffix):   # fileira de recomendação cujo id termina em `suffix` (o prefixo é a instância do provedor)
    for f in api('music/recommendations'):
        if f['item_id'].endswith(suffix): return items(api('music/recommendations/items', provider=f['provider'], item_id=f['item_id']))
    return []

def _build():
    out = {'ok': True, 'rows': {}, 'at': int(time.time())}
    for k, f in (('recent', lambda: api('music/recently_played_items', limit=24)),
                 ('liked', lambda: api('music/tracks/library_items', favorite=True, limit=200, order_by='timestamp_added_desc')),
                 ('playlists', lambda: api('music/playlists/library_items', limit=500))):
        try: out['rows'][k] = items(f())
        except Exception as e: print('music', k, e, flush=True); out['rows'][k] = []
    for k, s in (('mixes', 'mixed_for_you'), ('most', 'most_played_tracks'), ('forgotten', 'forgotten_tracks')):
        try: out['rows'][k] = _rec(s)
        except Exception as e: print('music', k, e, flush=True); out['rows'][k] = []
    out['rows']['playlists'].sort(key=lambda i: i['channel'] in AUTO)   # as da casa primeiro
    out['ok'] = any(out['rows'].values())
    return out

def home():
    def work():
        try:
            v = _build()
            with _lock:
                if v['ok'] or not _home['v']: _home['v'] = v   # falha passageira não apaga o que estava bom
                _home['t'] = time.time()
        finally: _home['busy'] = False
    with _lock: v, old, busy = _home['v'], time.time() - _home['t'] > 120, _home['busy']
    if old and not busy:
        _home['busy'] = True
        if v and v['ok']: threading.Thread(target=work, daemon=True).start()   # devolve o que tem e atualiza por trás
        else: work()
    return _home['v'] or {'ok': False, 'rows': {}}

def search(q):
    q = q.strip()[:60]
    if len(q) < 2: return {'q': q, 'items': []}
    d = api('music/search', search_query=q, media_types=['track', 'artist', 'album', 'playlist'], limit=12)
    return {'q': q, 'items': items((d.get('artists') or [])[:3] + (d.get('tracks') or []) + (d.get('albums') or [])[:6] + (d.get('playlists') or [])[:6])}

_peek = {}
def peek(uri):   # artista da primeira faixa da playlist: o groupie já vai buscando as fotos enquanto o foco está nela
    m = re.fullmatch(r'([\w\-.]+)://playlist/(.+)', uri)
    if not m: return {'main': ''}
    if uri not in _peek or time.time() - _peek[uri][0] > 600:
        L = api('music/playlists/playlist_tracks', _t=10, item_id=m[2], provider_instance_id_or_domain=m[1]) or []
        if len(_peek) > 200: _peek.clear()
        _peek[uri] = (time.time(), next((a['name'] for x in L[:1] for a in x.get('artists') or [] if a.get('name')), ''))
    return {'main': _peek[uri][1]}

# ---------------- players e fila ----------------
def players(uuid=''):
    out = []
    for p in api('players/all'):
        me = bool(uuid) and ((p.get('device_info') or {}).get('identifiers') or {}).get('uuid') == uuid
        if not p.get('available') or p['player_id'] in HIDE: continue
        if p.get('hide_in_ui') and not me and p.get('playback_state') != 'playing': continue
        out.append({'id': p['player_id'], 'name': p.get('display_name') or p['name'], 'state': p.get('playback_state'), 'me': me})
    return sorted(out, key=lambda p: (not p['me'], p['name'].lower()))

_fav = {}
def _liked(mi):
    u = mi.get('uri')
    if mi.get('favorite') or not u: return bool(u)
    if u not in _fav:
        try: _fav[u] = bool(api('music/item_by_uri', _t=5, uri=u).get('favorite'))
        except Exception: return False
    return _fav[u]

def now(q):   # mesmo formato do /np do groupie, preso à fila `q`
    if not q: return {'playing': False}
    try: Q = api('player_queues/get', _t=6, queue_id=q)
    except Exception: return {'playing': False}
    def meta(ci):
        mi = (ci or {}).get('media_item') or {}
        ar = next((a['name'] for a in mi.get('artists') or [] if a.get('name')), '')   # só o principal: "Gorillaz, De La Soul" não acha foto, biografia nem letra
        return mi, {'artist': ar, 'track': mi.get('name'), 'album': (mi.get('album') or {}).get('name')} if mi.get('name') else None
    ci = (Q or {}).get('current_item')
    mi, m = meta(ci)
    if not m: return {'playing': False}
    pos = Q.get('elapsed_time')
    if pos is not None and Q.get('elapsed_time_last_updated') and Q['state'] == 'playing': pos += time.time() - Q['elapsed_time_last_updated']
    return dict(m, playing=True, art=_img(ci, 600) or _img(mi, 600) or None, player='ma:' + q, paused=Q['state'] != 'playing', duration=ci.get('duration'),
                position=pos, liked=_liked(mi), next=meta(Q.get('next_item'))[1], shuffle=bool(Q.get('shuffle_enabled')), index=Q.get('current_index'))

def queue(q):
    i = (api('player_queues/get', queue_id=q) or {}).get('current_index') or 0
    a = max(0, i - 3)
    L = api('player_queues/items', queue_id=q, limit=60, offset=a)
    return {'items': [{'i': a + n, 'title': x.get('name') or '', 'cur': a + n == i} for n, x in enumerate(L)]}

def rate(r):   # curtir/não curtir é do groupie (RATE_HOOK dele decide o serviço)
    if not GROUPIE or r not in ('like', 'unlike', 'dislike'): return False
    with urllib.request.urlopen(f'{GROUPIE}/ctl?cmd={r}', timeout=50) as f: ok = bool(json.loads(f.read()).get('ok'))
    _fav.clear()
    return ok

def cmd(j):
    c, q = j.get('cmd'), str(j.get('q') or '')
    if c == 'rate': return rate(j.get('rate'))
    if not re.fullmatch(r'[\w\-.:]{3,80}', q): return False
    if c == 'play':
        u = [str(x) for x in (j.get('uris') or [])[:100]]
        if not u or not all('://' in x and not x.startswith(('http', 'file')) for x in u): return False
        a = {'queue_id': q, 'media': u if len(u) > 1 else u[0], 'option': j['option'] if j.get('option') in ('replace', 'next', 'add') else 'replace'}
        if j.get('radio'): a['radio_mode'] = True
        api('player_queues/play_media', _t=40, **a)
    elif c == 'toggle': api('player_queues/' + ('resume' if now(q).get('paused') else 'pause'), queue_id=q)
    elif c == 'previous':   # o "previous" do MA só reinicia a faixa depois de alguns segundos; aqui é sempre a anterior
        i = (api('player_queues/get', queue_id=q) or {}).get('current_index') or 0
        api('player_queues/play_index', queue_id=q, index=max(0, i - 1))
    elif c in ('next', 'pause', 'stop'): api('player_queues/' + c, queue_id=q)
    elif c == 'jump': api('player_queues/play_index', queue_id=q, index=int(j['index']))
    elif c == 'shuffle': api('player_queues/shuffle', queue_id=q, shuffle_enabled=bool(j.get('on')))
    elif c == 'transfer':
        to = str(j.get('to') or '')
        if not re.fullmatch(r'[\w\-.:]{3,80}', to): return False
        api('player_queues/transfer', _t=30, source_queue_id=q, target_queue_id=to, auto_play=bool(j.get('auto', True)))
    else: return False
    return True

# ---------------- groupie na mesma origem ----------------
SHIM = r'''<style>#gear, #hud .keys { display: none !important; } .lite #lyr .c { background: var(--hot) !important; -webkit-background-clip: text !important; background-clip: text !important; color: transparent !important; text-shadow: none !important; }</style><script>(()=>{const f=window.fetch,Q=new URLSearchParams(location.search).get('mq')||'',C={next:'next',prev:'previous',playpause:'toggle'};
window.fetch=(u,o)=>{if(typeof u==='string'){if(u.startsWith('/np'))return f('/api/music/np?q='+encodeURIComponent(parent.musQ?parent.musQ():Q)+(parent.musOn&&parent.musOn()?'&tela=1':''),o);
if(u.startsWith('/cfg'))return f('/groupie/cfg',o);
if(u.startsWith('/ctl')){const c=new URLSearchParams(u.split('?')[1]).get('cmd');return f('/api/music/cmd',{method:'POST',body:JSON.stringify(C[c]?{cmd:C[c],q:parent.musQ()}:{cmd:'rate',rate:c})});}
if(u.startsWith('https://lrclib.net/api/get?'))return f('/groupie/lyrics?'+u.split('?')[1],o);
if(/^https:\/\/(coverartarchive\.org|assets\.fanart\.tv|(r2|www)\.theaudiodb\.com\/images)\//.test(u))return f('/groupie/img?u='+encodeURIComponent(u),{signal:o&&o.signal});}
return f(u,o);};})();</script>'''
_g = {'t': 0, 'v': None}
def groupie():
    if time.time() - _g['t'] > 60 or not _g['v']:
        with urllib.request.urlopen(GROUPIE + '/', timeout=10) as r: h = r.read().decode('utf-8')
        _g.update(t=time.time(), v=re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + SHIM, h, count=1))
    return _g['v'].encode()

def groupie_cfg():
    with urllib.request.urlopen(GROUPIE + '/cfg', timeout=8) as r: return r.read()

# imagens do groupie em disco: o Cache Storage do navegador não existe em http, e o coverartarchive leva ~10 s por capa
IMG_DIR = os.environ.get('MUSIC_IMG_DIR', '/data/music-img')
IMG_MAX = 500 * 2**20
IMG_OK = re.compile(r'https://(coverartarchive\.org/release/|assets\.fanart\.tv/|(r2|www)\.theaudiodb\.com/images/)[\w./%-]+')
def img(u):
    if not IMG_OK.fullmatch(u) or '..' in u: return None
    f = os.path.join(IMG_DIR, hashlib.sha1(u.encode()).hexdigest())
    try:
        with open(f, 'rb') as h: b = h.read()
        os.utime(f)
    except FileNotFoundError:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'skippy-tv'}), timeout=40) as r: b = r.read(12 * 2**20)
        if _mime(b) is None: return None
        os.makedirs(IMG_DIR, exist_ok=True); t = f'{f}.{threading.get_ident()}'
        with open(t, 'wb') as h: h.write(b)
        os.replace(t, f)
    return b, _mime(b)

# letra sincronizada: o LRCLIB tem várias versões da mesma gravação, algumas com segundos de erro; vale a que concorda com a maioria
def _lrc(t):
    o = [(int(m[1]) * 60 + float(m[2]), re.sub(r'\W+', ' ', m[3]).strip().lower()) for m in re.finditer(r'^\[(\d+):(\d+(?:\.\d+)?)\] *(.*)$', t or '', re.M)]
    return [x for x in o if x[1]]
def _agree(a, b):   # fração das linhas de `a` que existem em `b` quase no mesmo segundo (a média da música esconde trechos errados)
    T = {}
    for t, x in b: T.setdefault(x, []).append(t)
    return sum(1 for t, x in a if any(abs(t - u) < .6 for u in T.get(x, ()))) / len(a)
_lyr = {}
def lyrics(artist, track, album, dur):
    k = (artist.lower(), track.lower(), album.lower(), round(dur))
    if k in _lyr: return _lyr[k]
    def ask(path, **a):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://lrclib.net/api/' + path + '?' + urllib.parse.urlencode(a), headers={'User-Agent': 'skippy-tv'}), timeout=12) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            raise
    first = ask('get', artist_name=artist, track_name=track, **({'album_name': album} if album else {}), **({'duration': round(dur)} if dur else {})) or {}
    if first.get('instrumental'): return _lyr.setdefault(k, first)
    try: more = ask('search', artist_name=artist, track_name=track) or []
    except Exception: more = []
    C, seen = [], set()
    for d in [first] + more:
        L = _lrc(d.get('syncedLyrics'))
        if not L or d.get('id') in seen or (dur and d.get('duration') and abs(d['duration'] - dur) > 2.5): continue
        seen.add(d.get('id')); C.append((d, L))
    if not C: return _lyr.setdefault(k, first if first.get('syncedLyrics') else {})
    best = max(C, key=lambda c: sum(_agree(c[1], M) for _, M in C if M is not c[1]))   # empate: a primeira, que é a exata do LRCLIB
    if len(_lyr) > 500: _lyr.clear()
    return _lyr.setdefault(k, best[0])

_pool = concurrent.futures.ThreadPoolExecutor(6); _want = set()
def _later(u):
    if u in _want: return
    _want.add(u)
    def go():
        try: img(u)
        except Exception: pass
        finally: _want.discard(u)
    _pool.submit(go)
def img_http(u):   # o navegador só abre 6 conexões por servidor: capa lenta fora do disco vai pro site original, senão trava até o botão de pausa
    if u.startswith('https://coverartarchive.org/') and IMG_OK.fullmatch(u) and '..' not in u and not os.path.exists(os.path.join(IMG_DIR, hashlib.sha1(u.encode()).hexdigest())):
        _later(u); return u, 302
    return img(u)

def _mime(b): return 'image/jpeg' if b[:2] == b'\xff\xd8' else 'image/png' if b[:4] == b'\x89PNG' else 'image/webp' if b[8:12] == b'WEBP' else None

def warm():   # uma vez por dia: baixa as capas do mosaico que faltam e apaga as menos usadas acima do limite
    while True:
        try:
            U = set()
            for o in (0, 100, 200, 300):
                with urllib.request.urlopen(f'https://api.listenbrainz.org/1/stats/user/{urllib.parse.quote(GROUPIE_USER)}/releases?range=all_time&count=100&offset={o}', timeout=20) as r:
                    for x in json.load(r)['payload'].get('releases') or []:
                        if x.get('caa_id') and x.get('caa_release_mbid'): U.add(f"https://coverartarchive.org/release/{x['caa_release_mbid']}/{x['caa_id']}-250.jpg")
            def one(u):
                try: return bool(img(u))
                except Exception: return False
            n = sum(_pool.map(one, U))
            print(f'capas do mosaico: {n}/{len(U)} em disco', flush=True)
            L = sorted((e.stat().st_mtime, e.stat().st_size, e.path) for e in os.scandir(IMG_DIR)); tot = sum(x[1] for x in L)
            for _, s, p in L:
                if tot <= IMG_MAX: break
                os.remove(p); tot -= s
        except Exception as e: print('capas do mosaico:', type(e).__name__, e, flush=True)
        time.sleep(86400)
if MA and TOK and GROUPIE and GROUPIE_USER: threading.Thread(target=warm, daemon=True).start()

_tela = {}   # TV -> última vez que o groupie estava na tela
def descanso(ip):   # protetor de tela: se a TV parou no groupie (música pausada), continua nele com os artistas mais ouvidos
    if not (on() and GROUPIE and GROUPIE_USER) or time.time() - _tela.get(ip, 0) > 60: return ''
    return '/groupie/?source=local&lite=1&quick=1&rest=0&user=' + urllib.parse.quote(GROUPIE_USER)

def handle(p, q, ip=''):   # GET; devolve (corpo, tipo) ou None
    if p == '/api/music/np' and q.get('tela'): _tela[ip] = time.time()
    J = 'application/json'
    g = lambda k: q.get(k, [''])[0]
    if p == '/groupie/': return groupie(), 'text/html; charset=utf-8'
    if p == '/groupie/cfg': return groupie_cfg(), J
    if p == '/groupie/img': return img_http(g('u'))
    if p == '/groupie/lyrics': return json.dumps(lyrics(g('artist_name'), g('track_name'), g('album_name'), float(g('duration') or 0)), ensure_ascii=False).encode(), J
    f = {'/api/music/home': home, '/api/music/search': lambda: search(g('q')), '/api/music/players': lambda: {'players': players(g('uuid'))},
         '/api/music/np': lambda: now(g('q')), '/api/music/peek': lambda: peek(g('uri')), '/api/music/queue': lambda: queue(g('q'))}.get(p)
    return (json.dumps(f(), ensure_ascii=False).encode(), J) if f else None
