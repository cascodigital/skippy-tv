# Jellyfin: biblioteca (filmes/séries/episódios), "continuar", "chegou", o que está tocando, play remoto no app de TV,
# imagens (proxy /img: a chave nunca vai pro aparelho), trailer e marcar visto. Todos os itens saem no formato da Central.
# Env: JF_URL, JF_KEY (chave de API do servidor), JF_USER (nome do usuário dono do histórico);
# painel da pausa: GLANCES_URL, SERVER_LABEL, DISK_LABELS (ver abaixo).
import datetime, json, os, re, threading, time, urllib.parse, urllib.request

import en   # títulos em inglês; importa jf de volta, só usa em tempo de execução

URL = os.environ.get('JF_URL', 'http://jellyfin:8096').rstrip('/')
KEY = os.environ.get('JF_KEY', '')
USER_NAME = os.environ.get('JF_USER', '')
APP = 'org.jellyfin.androidtv'
ID_RE = r'[0-9a-f]{32}'
FIELDS = 'Overview,Genres,DateCreated,OfficialRating,CommunityRating,ProductionYear,PremiereDate,RemoteTrailers,ParentId,Path'

_lock = threading.Lock()
_uid = {'v': None}
_lib = {'t': 0, 'v': None}
_shows = {}
_wid = {'t': 0, 'v': None}


def call(path, body=None, method=None, timeout=15, **q):
    u = URL + path + ('?' + urllib.parse.urlencode(q) if q else '')
    req = urllib.request.Request(u, method=method or ('POST' if body is not None else 'GET'),
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': f'MediaBrowser Token="{KEY}"', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        t = r.read()
        return json.loads(t) if t[:1] in (b'{', b'[') else (t if t else None)


def uid():
    if not _uid['v']:
        _uid['v'] = next(u['Id'] for u in call('/Users') if u['Name'] == USER_NAME)
    return _uid['v']


def invalidate():
    with _lock:
        _lib['t'] = 0; _wid['t'] = 0
    _shows.clear()


# ---------------- imagens ----------------
KINDS = ('Primary', 'Backdrop', 'Logo', 'Thumb')

def img(iid, kind, w, h):
    return f'/img?{urllib.parse.urlencode({"id": iid, "t": kind, "w": w, "h": h})}' if iid else ''

def image_bytes(iid, kind, w, h):
    """Bytes da imagem (JPEG; logo em PNG por causa da transparência)."""
    if not re.fullmatch(ID_RE, iid or '') or kind not in KINDS: raise ValueError('imagem inválida')
    q = {'fillWidth': min(1280, int(w)), 'fillHeight': min(1280, int(h)), 'quality': 90}
    if kind == 'Logo': q['format'] = 'Png'
    u = f'{URL}/Items/{iid}/Images/{kind}?{urllib.parse.urlencode(q)}'
    with urllib.request.urlopen(u, timeout=15) as r:
        return r.read(), ('image/png' if kind == 'Logo' else 'image/jpeg')

def image_from(u):
    """Bytes a partir de um caminho /img?... (pros cards desenhados no servidor)."""
    q = urllib.parse.parse_qs(u.split('?', 1)[1]) if '?' in (u or '') else {}
    return image_bytes(q.get('id', [''])[0], q.get('t', [''])[0], q.get('w', ['300'])[0], q.get('h', ['300'])[0])[0]


# ---------------- itens ----------------
def _ts(s):
    """Data do Jellyfin (sempre UTC, '2026-12-20T20:32:26.3065941Z') em epoch."""
    try: return int(datetime.datetime.strptime(s[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp())
    except Exception: return 0

def _clean(t):
    return re.sub(r'\s*\(\d{4}\)$', '', t or '')

def meta(m):
    """Item do Jellyfin (Movie, Series, Episode) no formato da Central."""
    t = {'Movie': 'movie', 'Series': 'show', 'Episode': 'episode'}.get(m.get('Type'), (m.get('Type') or '').lower())
    ep = t == 'episode'; ud = m.get('UserData') or {}
    tags = m.get('ImageTags') or {}
    off = int((ud.get('PlaybackPositionTicks') or 0) / 1e7); dur = int((m.get('RunTimeTicks') or 0) / 1e7)
    series = m.get('SeriesId') if ep else None
    poster_id = series if ep else (m['Id'] if tags.get('Primary') else m.get('ParentPrimaryImageItemId') or m['Id'])
    art_id = (m.get('ParentBackdropItemId') or series) if ep else (m['Id'] if m.get('BackdropImageTags') else m.get('ParentBackdropItemId'))
    logo_id = m['Id'] if tags.get('Logo') else m.get('ParentLogoItemId')
    it = {
        'src': 'jf', 'type': t, 'key': m['Id'],
        'title': _clean(m.get('SeriesName') if ep else m.get('Name')),
        'year': m.get('ProductionYear'), 'genres': (m.get('Genres') or [])[:3], 'summary': m.get('Overview') or '',
        'rating': round(m['CommunityRating'], 1) if m.get('CommunityRating') else None, 'cr': m.get('OfficialRating'),
        'dur': dur // 60 if dur else None,
        'prog': round(off / dur, 3) if off and dur else 0,
        'left': (dur - off) // 60 if off and dur else None,
        'off': off,
        'watched': bool(ud.get('Played')) and not off,
        'added': _ts(m.get('DateCreated')), 'last': _ts(ud.get('LastPlayedDate')),
        'poster': img(poster_id, 'Primary', 240, 360),
        'art': img(art_id, 'Backdrop', 1280, 720),
        'logo': img(logo_id, 'Logo', 800, 300) if logo_id and not ep else '',
    }
    if ep:
        it.update(show=series, skey=m.get('SeasonId'), season=m.get('ParentIndexNumber'), episode=m.get('IndexNumber'),
                  eptitle=m.get('Name') or '', thumb=img(m['Id'] if tags.get('Primary') else None, 'Primary', 480, 270),
                  epsummary=m.get('Overview') or '', aired=(m.get('PremiereDate') or '')[:10] or None)
    en.apply(it, m)
    return it


def _items(**q):
    q.setdefault('Fields', FIELDS); q.setdefault('EnableUserData', 'true'); q.setdefault('Recursive', 'true')
    return call('/Items', userId=uid(), **q).get('Items', [])


def library():
    """Biblioteca inteira pra Central: filmes, séries (com contagem de episódios), continuar e chegou."""
    with _lock:
        if _lib['v'] and time.time() - _lib['t'] < 90: return _lib['v']
    movies = [meta(m) for m in _items(IncludeItemTypes='Movie', SortBy='SortName')]
    eps = _items(IncludeItemTypes='Episode', Fields='ParentId', EnableImages='false')
    agg = {}
    for e in eps:
        a = agg.setdefault(e.get('SeriesId'), {'leaves': 0, 'seen': 0, 'seasons': set(), 'added': 0})
        a['leaves'] += 1; a['seen'] += 1 if (e.get('UserData') or {}).get('Played') else 0
        a['seasons'].add(e.get('ParentIndexNumber'))
    shows = []
    for m in _items(IncludeItemTypes='Series', SortBy='SortName'):
        a = agg.get(m['Id'])
        if not a: continue   # pasta de série sem nenhum episódio no disco
        s = meta(m); s.update(leaves=a['leaves'], seen=a['seen'], seasons=len(a['seasons']))
        s['watched'] = s['leaves'] > 0 and s['seen'] >= s['leaves']
        shows.append(s)
    v = {'movies': movies, 'shows': shows, 'cont': cont(), 'recent': recent(movies, shows), 'at': int(time.time())}
    with _lock: _lib.update(t=time.time(), v=v)
    return v


# Último episódio visto de cada série, gravado por quem apaga os vistos do disco: sem o arquivo o item some do Jellyfin e o
# NextUp esquece a série. {SeriesId: {"title", "s", "e", "ts"}}. Opcional: sem o arquivo vale só o NextUp.
WATCHED = os.environ.get('JF_WATCHED', '/data/vistos-apagados.json')
WATCHED_DAYS = 112   # série parada há mais de 16 semanas sai do "Continuar"

def after_deleted(skip):
    """Próximo episódio das séries cujo último visto já foi apagado. `skip` = {série: último visto que o Jellyfin conhece}."""
    try:
        with open(WATCHED) as f: led = json.load(f)
    except FileNotFoundError: return [], {}
    except Exception as e: print('jf vistos', e, flush=True); return [], {}
    out, last = [], {}
    for sid, w in led.items():
        try:
            if w['ts'] < time.time() - WATCHED_DAYS * 86400 or w['ts'] <= skip.get(sid, -1): continue
            eps = call(f'/Shows/{sid}/Episodes', userId=uid(), Fields=FIELDS, EnableUserData='true').get('Items', [])
            nx = next((e for e in eps if (e.get('ParentIndexNumber') or 0, e.get('IndexNumber') or 0) > (w['s'], w['e'])
                       and not (e.get('UserData') or {}).get('Played')), None)
            if nx: out.append(meta(nx)); last[sid] = w['ts']
        except Exception as e: print('jf vistos', w.get('title') if isinstance(w, dict) else sid, e, flush=True)   # série removida = 404
    return out, last


def cont(n=24):
    """Continuar assistindo: o que está pela metade (mais recente primeiro) + próximo episódio das séries em andamento."""
    res = [meta(m) for m in call('/UserItems/Resume', userId=uid(), Limit=n, Fields=FIELDS,
                                 MediaTypes='Video', EnableUserData='true').get('Items', [])]
    nu = [meta(m) for m in call('/Shows/NextUp', userId=uid(), Limit=n, Fields=FIELDS, EnableUserData='true',
                                EnableResumable='false', EnableRewatching='false').get('Items', [])]
    # ordem de uso: a série/filme mexido por último na frente
    last = {}
    for m in _items(IncludeItemTypes='Episode,Movie', Filters='IsPlayed', SortBy='DatePlayed', SortOrder='Descending', Limit=200,
                    Fields='ParentId', EnableImages='false'):
        k = m.get('SeriesId') or m['Id']
        last.setdefault(k, _ts((m.get('UserData') or {}).get('LastPlayedDate')))
    gone, glast = after_deleted(last)
    last.update(glast)
    out, seen = list(res), {x['show'] for x in res if x.get('show')}   # pela metade > depois do apagado > NextUp
    for x in gone + nu:
        if x['show'] not in seen: out.append(x); seen.add(x['show'])
    for x in out:
        x['_u'] = max(x.get('last') or 0, last.get(x.get('show') or x['key'], 0))
    out.sort(key=lambda x: -x['_u'])
    for x in out: x.pop('_u', None)
    return out[:n]


def recent(movies=None, shows=None, n=20):
    """Chegou na biblioteca: episódio novo vira a série (com selo), filme novo fica como filme."""
    lat = _items(IncludeItemTypes='Movie,Episode', SortBy='DateCreated', SortOrder='Descending', Limit=80, Fields='DateCreated,ParentId')
    movies = movies if movies is not None else []; shows = shows if shows is not None else []
    out, keys = [], set()
    for m in lat:
        if m.get('Type') == 'Episode':
            s = next((x for x in shows if x['key'] == m.get('SeriesId')), None)
            if s and s['key'] not in keys:
                out.append(dict(s, badge='Episódio novo', added=_ts(m.get('DateCreated')))); keys.add(s['key'])
        else:
            mv = next((x for x in movies if x['key'] == m['Id']), None)
            if mv and mv['key'] not in keys:
                out.append(dict(mv, badge='Filme novo')); keys.add(mv['key'])
        if len(out) >= n: break
    return out


def show(key):
    if not re.fullmatch(ID_RE, key or ''): return None
    c = _shows.get(key)
    if c and time.time() - c[0] < 60: return c[1]
    m = call(f'/Items/{key}', userId=uid())
    s = meta(m)
    seasons = [{'key': x['Id'], 'n': x.get('IndexNumber'), 'title': x.get('Name') or '',
                'poster': img(x['Id'] if (x.get('ImageTags') or {}).get('Primary') else key, 'Primary', 240, 360),
                'leaves': (x.get('UserData') or {}).get('UnplayedItemCount', 0), 'seen': 0}
               for x in call(f'/Shows/{key}/Seasons', userId=uid(), Fields='ItemCounts', EnableUserData='true').get('Items', [])]
    eps = [meta(e) for e in call(f'/Shows/{key}/Episodes', userId=uid(), Fields=FIELDS, EnableUserData='true').get('Items', [])]
    for se in seasons:   # contagem real a partir dos episódios que existem no disco
        mine = [e for e in eps if e.get('skey') == se['key']]
        se['leaves'], se['seen'] = len(mine), sum(1 for e in mine if e['watched'])
    seasons = [x for x in seasons if x['leaves']]
    s.update(leaves=len(eps), seen=sum(1 for e in eps if e['watched']), seasons=len(seasons))
    nxt = next((e for e in eps if e['prog']), None)
    if not nxt:
        last = max((i for i, e in enumerate(eps) if e['watched']), default=-1)
        nxt = next((e for e in eps[last + 1:] if not e['watched']), eps[0] if eps else None)
    v = {'show': s, 'seasons': seasons, 'eps': eps, 'next': nxt['key'] if nxt else None}
    _shows[key] = (time.time(), v)
    return v


def mark(key, watched):
    if not re.fullmatch(ID_RE, str(key or '')): return False
    call(f'/UserPlayedItems/{key}', userId=uid(), method='POST' if watched else 'DELETE')
    invalidate()
    return True


# ---------------- o que está tocando / widget / frases ----------------
def sessions():
    return call('/Sessions', ActiveWithinSeconds=600)

def now():
    """Primeira sessão tocando algo: {show, title, left, player, state, item}."""
    for s in sessions():
        m = s.get('NowPlayingItem')
        if not m: continue
        ps = s.get('PlayState') or {}
        pos = int((ps.get('PositionTicks') or 0) / 1e7); dur = int((m.get('RunTimeTicks') or 0) / 1e7)
        return {'show': _clean(m.get('SeriesName') or m.get('Name')), 'title': m.get('Name'),
                'left': max(0, (dur - pos) // 60), 'player': s.get('DeviceName') or '',
                'state': 'paused' if ps.get('IsPaused') else 'playing', 'item': m, 'pos': pos, 'dur': dur,
                'ip': (s.get('RemoteEndPoint') or '').split(':')[0]}
    return None


def _w(it, kind):
    ep = it['type'] == 'episode'
    return dict(it, kind=kind, show=it['title'],
                sub=(f"T{it.get('season') or '?'} · E{it.get('episode') or '?'}  {it.get('eptitle') or ''}" if ep
                     else ' · '.join(x for x in [str(it.get('year') or ''), f"{it['dur']} min" if it.get('dur') else ''] if x)),
                poster=it['poster'].replace('w=240', 'w=200').replace('h=360', 'h=300') if it.get('poster') else '',
                art=it['art'].replace('w=1280', 'w=640').replace('h=720', 'h=360') if it.get('art') else '')


def week():
    since = time.time() - 7 * 86400
    h = [m for m in _items(IncludeItemTypes='Episode,Movie', Filters='IsPlayed', SortBy='DatePlayed', SortOrder='Descending',
                           Limit=300, Fields='ParentId', EnableImages='false')
         if _ts((m.get('UserData') or {}).get('LastPlayedDate')) >= since]
    eps = sum(1 for x in h if x['Type'] == 'Episode'); movies = sum(1 for x in h if x['Type'] == 'Movie')
    shows = {}
    for x in h:
        if x['Type'] == 'Episode': shows[x.get('SeriesName')] = shows.get(x.get('SeriesName'), 0) + 1
    top = max(shows, key=shows.get) if shows else None
    return {'eps': eps, 'movies': movies, 'top': _clean(top) if top else None, 'top_n': shows.get(top, 0)}


def widget():
    """Widget da home (órbita): agora, continuar, próximo episódio, chegou e a semana."""
    with _lock:
        if _wid['v'] and time.time() - _wid['t'] < 60: return _wid['v']
    v = {'now': None, 'cont': [], 'next': None, 'new': [], 'week': None, 'at': int(time.time())}
    try:
        n = now()
        if n:
            it = _w(meta(call(f"/Items/{n['item']['Id']}", userId=uid())), 'now')
            dur = n['dur'] or 0
            it.update(state=n['state'], player=n['player'], prog=round(n['pos'] / dur, 3) if dur else 0,
                      left=(dur - n['pos']) // 60 if dur else None)
            v['now'] = it
    except Exception as e: print('jf now', e, flush=True)
    try:
        c = cont(12)
        v['cont'] = [_w(x, 'cont') for x in c if x.get('prog')][:3]
        nx = [x for x in c if not x.get('prog') and x['type'] == 'episode']
        if nx: v['next'] = _w(nx[0], 'next')
    except Exception as e: print('jf cont', e, flush=True)
    try:
        lib = library()
        v['new'] = [_w(x, 'new') for x in lib['recent'][:4]]
    except Exception as e: print('jf new', e, flush=True)
    try: v['week'] = week()
    except Exception as e: print('jf week', e, flush=True)
    with _lock: _wid.update(t=time.time(), v=v)
    return v


# ---------------- play remoto no app de TV ----------------
def play(iid, off, ip, wait=12):
    """Manda o app do Jellyfin do aparelho `ip` tocar `iid` a partir de `off` segundos. O app precisa estar aberto
    (com ele no fundo a sessão some, medido 20/12/2026): quem chama abre o app e chama isto logo depois.
    Confere a posição 4 s depois e manda Seek se começou do zero (1 corrida em 6, medido)."""
    if not re.fullmatch(ID_RE, iid or ''): return {'ok': False, 'erro': 'id'}
    off = max(0, int(off or 0))
    if off:   # a biblioteca da página tem cache de 90 s: a posição salva agora no servidor ganha (medido 20/12/2026)
        try:
            pos = ((call(f'/Users/{uid()}/Items/{iid}') or {}).get('UserData') or {}).get('PlaybackPositionTicks') or 0
            if pos / 1e7 - 3 > off: off = int(pos / 1e7) - 3
        except Exception:
            pass
    invalidate()
    sid, t0 = None, time.time()
    while time.time() - t0 < wait:
        tvs = [s for s in sessions() if s.get('SupportsRemoteControl') and s.get('Client', '').startswith('Jellyfin for Android')]
        mine = [s for s in tvs if (s.get('RemoteEndPoint') or '').split(':')[0] == ip]
        if mine: sid = mine[0]['Id']; break
        time.sleep(0.4)
    if not sid: return {'ok': False, 'erro': 'app do Jellyfin não conectou'}
    found = round(time.time() - t0, 1)
    _post(f'/Sessions/{sid}/Playing', playCommand='PlayNow', itemIds=iid, startPositionTicks=off * 10_000_000)
    seek = False
    if off > 30:
        time.sleep(4)
        for s in sessions():
            if s['Id'] == sid and (s.get('NowPlayingItem') or {}).get('Id') == iid:
                pos = (s.get('PlayState') or {}).get('PositionTicks') or 0
                if pos / 1e7 < off - 30:
                    _post(f'/Sessions/{sid}/Playing/Seek', seekPositionTicks=off * 10_000_000); seek = True
    invalidate()
    return {'ok': True, 'sessao_em': found, 'seek': seek}


def _post(path, **q):
    req = urllib.request.Request(URL + path + '?' + urllib.parse.urlencode(q), method='POST', data=b'',
                                 headers={'Authorization': f'MediaBrowser Token="{KEY}"'})
    with urllib.request.urlopen(req, timeout=10) as r: return r.status


# ---------------- trailer ----------------
_trailer = {}
def trailer(key, cookies=None):
    """Trailer do filme/série. Vídeo: o do Jellyfin (RemoteTrailers, TMDb) ou, sem ele, o 1º resultado do YouTube pra
    "<título> <ano> trailer". Devolve `url` = MP4 SÓ DE VÍDEO até 720p (o fundo da Central toca mudo; o YouTube não
    oferece mais MP4 progressivo com áudio pra maioria, medido 20/12/2026) e `yt` = link do vídeo pra tela cheia com som
    no app do YouTube."""
    if not re.fullmatch(ID_RE, key or ''): return {'url': None}
    c = _trailer.get(key)
    if c and time.time() - c[0] < 3 * 3600: return c[1]
    v = {'url': None, 'yt': None}
    try:
        import yt_dlp
        m = call(f'/Items/{key}', userId=uid())
        if m.get('Type') == 'Episode': m = call(f"/Items/{m['SeriesId']}", userId=uid())
        o = {'quiet': True, 'no_warnings': True, 'skip_download': True, 'socket_timeout': 15,
             'format': 'bv*[ext=mp4][vcodec^=avc1][height<=720]/bv*[ext=mp4][height<=720]/b[ext=mp4]'}
        if cookies and os.path.exists(cookies): o['cookiefile'] = cookies
        urls = [t['Url'] for t in m.get('RemoteTrailers') or [] if 'youtu' in (t.get('Url') or '')][:2]
        kind = 'série' if m.get('Type') == 'Series' else 'filme'
        urls.append(f"ytsearch1:{_clean(m.get('OriginalTitle') or m.get('Name'))} {m.get('ProductionYear') or ''} {kind} trailer")
        for u in urls:
            try:
                with yt_dlp.YoutubeDL(o) as y: info = y.extract_info(u, download=False)
                if info.get('entries'): info = info['entries'][0]
                if info.get('url') and info.get('id'):
                    v = {'url': info['url'], 'yt': f"https://www.youtube.com/watch?v={info['id']}", 'title': info.get('title')}; break
            except Exception as e: print('trailer yt', u, str(e)[:120], flush=True)
    except Exception as e:
        print('trailer', key, e, flush=True)
    _trailer[key] = (time.time(), v)
    return v


# ---------------- painel da pausa (20/12/2026) ----------------
# O Shield mostra /pausa por cima do player do Jellyfin enquanto ele está pausado (Pausa.java ouve a MediaSession).
# Esta função junta o que o servidor sabe da sessão daquele IP: arquivo, fluxos, método de play, transcodificação.
GLANCES = os.environ.get('GLANCES_URL', '')   # vazio = sem CPU/temperatura no painel da pausa
# rótulos do painel da pausa: SERVER_LABEL ("SERVIDOR NAS"), DISK_LABELS ('{"/movies/": "HD interno", "/nas-": "NAS (rede)"}')
SERVER_LABEL = os.environ.get('SERVER_LABEL', 'servidor')
DISK_LABELS = json.loads(os.environ.get('DISK_LABELS') or '{}')
_LANG = {'por': 'Português', 'eng': 'Inglês', 'spa': 'Espanhol', 'jpn': 'Japonês', 'fra': 'Francês', 'deu': 'Alemão',
         'ita': 'Italiano', 'kor': 'Coreano', 'zho': 'Chinês', 'rus': 'Russo', 'und': '?'}
_LANG_EN = {'por': 'Portuguese', 'eng': 'English', 'spa': 'Spanish', 'jpn': 'Japanese', 'fra': 'French', 'deu': 'German',
            'ita': 'Italian', 'kor': 'Korean', 'zho': 'Chinese', 'rus': 'Russian', 'und': '?'}
_VC = {'hevc': 'HEVC (H.265)', 'h264': 'AVC (H.264)', 'av1': 'AV1', 'vp9': 'VP9', 'mpeg2video': 'MPEG-2', 'vc1': 'VC-1'}
_AC = {'eac3': 'Dolby Digital Plus', 'ac3': 'Dolby Digital', 'truehd': 'Dolby TrueHD', 'dts': 'DTS', 'aac': 'AAC',
       'flac': 'FLAC', 'opus': 'Opus', 'mp3': 'MP3', 'pcm_s16le': 'PCM', 'pcm_s24le': 'PCM 24-bit'}


def _glances():
    out = {'nome': SERVER_LABEL}
    if not GLANCES: return out
    try:
        def g(p):
            with urllib.request.urlopen(GLANCES + p, timeout=2) as r: return json.loads(r.read())
        q = g('/api/4/quicklook')
        out |= {'cpu': round(q.get('cpu') or 0), 'mem': round(q.get('mem') or 0), 'load': round((q.get('load') or 0), 1)}
        t = [x['value'] for x in g('/api/4/sensors') if x.get('type') == 'temperature_core' and 'thermal' in (x.get('label') or '')]
        if t: out['temp'] = max(t)
    except Exception:
        pass
    return out


_FATOS = {}


def _fatos(m):
    """Frases sobre O QUE está passando (não sobre o arquivo), da própria biblioteca. Pares (português, inglês), em cache por item."""
    k = m.get('Id')
    if k in _FATOS: return _FATOS[k]
    out, U = [], uid()
    ep = m.get('Type') == 'Episode'
    base = (call(f'/Users/{U}/Items/{m["SeriesId"]}', Fields='Taglines,Studios,People,Genres') or {}) if ep and m.get('SeriesId') else m
    tag = (m.get('Taglines') or base.get('Taglines') or [None])[0]
    if tag: out.append((f'“{tag}”',) * 2)
    try:
        if ep:
            eps = (call(f'/Shows/{m["SeriesId"]}/Episodes', userId=U, seasonId=m.get('SeasonId'), Fields='UserData') or {}).get('Items') or []
            i = m.get('IndexNumber')
            if i:   # episódio visto sai do disco: só dá pra contar o que ainda tem pela frente
                resta = sum(1 for e in eps if (e.get('IndexNumber') or 0) > i)
                out.append((f'Episódio {i} da temporada {m.get("ParentIndexNumber")}. '
                            + (f'Tem mais {resta} esperando depois deste.' if resta else 'Depois deste, acabou o que tem no disco.'),
                            f'Season {m.get("ParentIndexNumber")}, episode {i}. '
                            + (f'{resta} more waiting after this one.' if resta else 'After this one, there is nothing left on the disk.')))
    except Exception: pass
    st = [x['Name'] for x in (base.get('Studios') or m.get('Studios') or [])][:2]
    if st: out.append((('Produção ' if not ep else 'Série original ') + ' / '.join(st) + '.', ('Produced by ' if not ep else 'Original series: ') + ' / '.join(st) + '.'))
    gente = (m.get('People') or []) + [p for p in (base.get('People') or []) if p not in (m.get('People') or [])]
    dire = [p for p in gente if p.get('Type') == 'Director'][:1]
    atores = [p for p in gente if p.get('Type') in ('Actor', 'GuestStar')][:8]
    aqui = {m.get('Id'), m.get('SeriesId')}
    for p in dire + atores:
        try:
            r = (call('/Items', userId=U, PersonIds=p['Id'], Recursive='true', IncludeItemTypes='Movie,Series', Limit=6,
                      SortBy='CommunityRating', SortOrder='Descending') or {}).get('Items') or []
            r = [x for x in r if x.get('Id') not in aqui]
            if not r: continue
            nomes = ', '.join(x['Name'] for x in r[:2])
            nen = ', '.join((meta(x).get('en') or {}).get('title') or x['Name'] for x in r[:2])
            if p.get('Type') == 'Director': out.append((f'{p["Name"]}, que dirigiu este, também tem {nomes} na sua biblioteca.',
                                                            f'{p["Name"]}, who directed this, also has {nen} in your library.'))
            else:
                papel, role = (f' (aqui, {p["Role"]})', f' ({p["Role"]} here)') if p.get('Role') else ('', '')
                out.append((f'{p["Name"]}{papel} também está em {nomes}, na biblioteca.', f'{p["Name"]}{role} is also in {nen}, in your library.'))
            if len(out) >= 6: break
        except Exception: pass
    nota = base.get('CommunityRating') or m.get('CommunityRating')
    crit = base.get('CriticRating') or m.get('CriticRating')
    if crit: out.append((f'Crítica: {crit}% no Rotten Tomatoes' + (f'; público: {nota:.1f}/10.' if nota else '.'),
                         f'Critics: {crit}% on Rotten Tomatoes' + (f'; audience: {nota:.1f}/10.' if nota else '.')))
    _FATOS[k] = out
    if len(_FATOS) > 200: _FATOS.pop(next(iter(_FATOS)))
    return out


def pausa(ip, lang='pt'):
    L = _LANG_EN if lang == 'en' else _LANG
    s = next((s for s in sessions() if s.get('NowPlayingItem') and (s.get('RemoteEndPoint') or '').split(':')[0] == ip), None)
    if not s: return {'ok': False}
    n, ps, ti = s['NowPlayingItem'], s.get('PlayState') or {}, s.get('TranscodingInfo') or {}
    m = call(f'/Users/{uid()}/Items/{n["Id"]}', Fields='MediaSources,Path,People,Genres,Studios,Taglines') or {}
    src = next((x for x in (m.get('MediaSources') or []) if x.get('Id') == ps.get('MediaSourceId')), None) or (m.get('MediaSources') or [{}])[0]
    st = src.get('MediaStreams') or []
    v = next((x for x in st if x.get('Type') == 'Video'), {})
    ai, si = ps.get('AudioStreamIndex'), ps.get('SubtitleStreamIndex')
    a = next((x for x in st if x.get('Type') == 'Audio' and x.get('Index') == ai), None) or next((x for x in st if x.get('Type') == 'Audio'), {})
    sub = next((x for x in st if x.get('Type') == 'Subtitle' and x.get('Index') == si), None) if si is not None and si >= 0 else None
    path = src.get('Path') or m.get('Path') or ''
    pos = int((ps.get('PositionTicks') or 0) / 1e7); dur = int((m.get('RunTimeTicks') or n.get('RunTimeTicks') or 0) / 1e7)
    ep = m.get('Type') == 'Episode'
    hdr = v.get('VideoRangeType') or v.get('VideoRange') or ''
    res = f"{v.get('Width')}×{v.get('Height')}" if v.get('Width') else ''
    w = v.get('Width') or 0
    rot = '4K' if w >= 3200 else '1080p' if w >= 1800 else '720p' if w >= 1200 else 'SD' if w else ''
    lv = v.get('Level')
    video = {'rotulo': rot, 'codec': _VC.get(v.get('Codec'), (v.get('Codec') or '').upper()), 'perfil': v.get('Profile'),
             'nivel': (f'{lv // 30}.{(lv % 30) // 3}' if v.get('Codec') == 'hevc' and lv else f'{lv / 10:g}' if lv else None),
             'res': res, 'aspecto': v.get('AspectRatio'), 'fps': round(v['RealFrameRate'], 3) if v.get('RealFrameRate') else None,
             'bits': v.get('BitDepth'), 'pixel': v.get('PixelFormat'), 'hdr': hdr,
             'cor': ' / '.join(x for x in (v.get('ColorPrimaries'), v.get('ColorTransfer')) if x),
             'kbps': round((v.get('BitRate') or 0) / 1000) or None, 'entrelacado': v.get('IsInterlaced')}
    audio = {'codec': _AC.get(a.get('Codec'), (a.get('Codec') or '').upper()), 'perfil': a.get('Profile'),
             'canais': a.get('ChannelLayout') or a.get('Channels'), 'hz': a.get('SampleRate'), 'bits': a.get('BitDepth'),
             'kbps': round((a.get('BitRate') or 0) / 1000) or None, 'idioma': L.get(a.get('Language'), a.get('Language') or ''),
             'titulo': a.get('Title') or '', 'atmos': 'atmos' in ((a.get('Profile') or '') + (a.get('DisplayTitle') or '')).lower(),
             'faixas': sum(1 for x in st if x.get('Type') == 'Audio')}
    legenda = {'ativa': bool(sub), 'idioma': L.get((sub or {}).get('Language'), (sub or {}).get('Language') or ''),
               'formato': ((sub or {}).get('Codec') or '').upper(), 'externa': (sub or {}).get('IsExternal'),
               'forcada': (sub or {}).get('IsForced'), 'sdh': (sub or {}).get('IsHearingImpaired') or 'sdh' in ((sub or {}).get('DisplayTitle') or '').lower(),
               'faixas': sum(1 for x in st if x.get('Type') == 'Subtitle')}
    disco = next((r for pre, r in DISK_LABELS.items() if path.startswith(pre)), '')
    trans = None
    if ti:
        trans = {'video': ti.get('VideoCodec'), 'audio': ti.get('AudioCodec'), 'container': ti.get('Container'), 'kbps': round((ti.get('Bitrate') or 0) / 1000) or None,
                 'hw': ti.get('HardwareAccelerationType'), 'fps': ti.get('Framerate'), 'pct': ti.get('CompletionPercentage'),
                 'direto_video': ti.get('IsVideoDirect'), 'direto_audio': ti.get('IsAudioDirect'),
                 'motivos': ti.get('TranscodeReasons') or []}
    return {
        'ok': True, 'pausado': bool(ps.get('IsPaused')),
        'titulo': _clean(m.get('SeriesName') if ep else m.get('Name')),
        'ep': {'t': m.get('ParentIndexNumber'), 'e': m.get('IndexNumber'), 'nome': m.get('Name')} if ep else None,
        'ano': m.get('ProductionYear'), 'nota': round(m['CommunityRating'], 1) if m.get('CommunityRating') else None,
        'generos': (m.get('Genres') or [])[:3],
        'direcao': [p['Name'] for p in (m.get('People') or []) if p.get('Type') == 'Director'][:2],
        'logo': img(m['Id'] if (m.get('ImageTags') or {}).get('Logo') else m.get('ParentLogoItemId'), 'Logo', 800, 300)
                if (m.get('ImageTags') or {}).get('Logo') or m.get('ParentLogoItemId') else '',
        'pos': pos, 'dur': dur,
        'arquivo': {'nome': path.rsplit('/', 1)[-1], 'disco': disco, 'container': (src.get('Container') or '').upper(),
                    'bytes': src.get('Size'), 'kbps': round((src.get('Bitrate') or 0) / 1000) or None},
        'video': video, 'audio': audio, 'legenda': legenda,
        'metodo': ps.get('PlayMethod'), 'transcode': trans,
        'cliente': {'app': f"{s.get('Client', '')} {s.get('ApplicationVersion', '')}".strip(), 'aparelho': s.get('DeviceName'), 'ip': ip},
        'servidor': _glances(),
        'fatos': [f[lang == 'en'] for f in _fatos(m)],
    }
