# skippy-cards: desenha os cards do canal "Skippy" do Shield (Jellyfin + HASS) e serve /feed.json + /c/*.png
import io, json, os, random, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
import quips, jf, hub, re
import music, arr

HOUSE = json.load(open(os.environ.get('HOUSE_JSON', os.path.join(os.environ.get('APP_DIR', '/app'), 'house.json'))))   # docs/HOUSE.md
HASS = os.environ.get('HASS_URL', HOUSE['hass']['url'])
HASS_TOKEN = os.environ['HASS_TOKEN']
PUBLIC = os.environ.get('PUBLIC_URL', HOUSE['server']['public_url'])
OUT = os.environ.get('OUT_DIR', '/data/c')
F = os.environ.get('APP_DIR', '/app') + '/fonts/'
APPD = os.environ.get('APP_DIR', '/app')
WALL = APPD + '/wallpaper.jpg'
TTL = 240
W, H = 960, 540
CYAN = (92, 225, 255)
NAVY = (5, 11, 20)
os.makedirs(OUT, exist_ok=True)

def font(name, size, var=None):
    f = ImageFont.truetype(F + name, size)
    if var: f.set_variation_by_name(var)
    return f

ORB = lambda s: font('Orbitron.ttf', s, 'SemiBold')
RAJ = lambda s: font('Rajdhani-SemiBold.ttf', s)
RAJB = lambda s: font('Rajdhani-Bold.ttf', s)

def get(url, headers=None, timeout=15):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def jf_img(u):
    """Imagem da biblioteca a partir do caminho /img?id=&t=&w=&h= (o mesmo que os aparelhos usam)."""
    return Image.open(io.BytesIO(jf.image_from(u))).convert('RGBA')

def hass(entity):
    try:
        return json.loads(get(f'{HASS}/api/states/{entity}', {'Authorization': f'Bearer {HASS_TOKEN}'}, 8))
    except Exception:
        return {'state': 'unavailable', 'attributes': {}}

class dr:
    """ImageDraw que compõe cada traço com alpha por cima (desenhar direto em RGBA substitui o pixel)."""
    def __init__(self, im): self.im = im
    def textlength(self, *a, **k): return ImageDraw.Draw(self.im).textlength(*a, **k)
    def __getattr__(self, name):
        def f(*a, **k):
            lay = Image.new('RGBA', self.im.size, (0, 0, 0, 0)); getattr(ImageDraw.Draw(lay), name)(*a, **k)
            self.im.alpha_composite(lay)
        return f

# ---------- moldura HUD comum ----------
CUT = 40
POLY = [(CUT, 0), (W, 0), (W, H - CUT), (W - CUT, H), (0, H), (0, CUT)]

MOOD = {'normal': CYAN, 'alerta': (255, 75, 85), 'rara': (255, 200, 80)}

def frame(im, chip=None, col=None):
    col = col or CYAN
    msk = Image.new('L', (W, H), 0); ImageDraw.Draw(msk).polygon(POLY, fill=255)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(im, (0, 0), msk)
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
    for y in range(0, H, 4):
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, 40))
    sl.putalpha(ImageChops.multiply(sl.split()[3], msk)); out.alpha_composite(sl)
    d = dr(out)
    d.line(POLY + [POLY[0]], fill=col + (150,), width=3)
    d.line([(CUT + 14, 10), (CUT + 170, 10)], fill=col + (240,), width=5)
    d.line([(W - 190, H - 11), (W - CUT - 14, H - 11)], fill=col + (240,), width=5)
    if chip:
        f = ORB(22); tw = d.textlength(chip, font=f)
        d.polygon([(30, 30), (30 + tw + 46, 30), (30 + tw + 62, 46), (30 + tw + 46, 62), (30, 62)], fill=NAVY + (210,))
        d.line([(30, 30), (30 + tw + 46, 30), (30 + tw + 62, 46), (30 + tw + 46, 62), (30, 62), (30, 30)], fill=col + (200,), width=2)
        d.rectangle([40, 41, 49, 50], fill=col + (255,))
        d.text((60, 33), chip, font=f, fill=(225, 248, 255, 255))
    return out

def grade(bg):
    # unifica a paleta: escurece, puxa para navy/ciano e cria gradiente de leitura à esquerda/embaixo
    bg = ImageOps.fit(bg.convert('RGB'), (W, H), Image.LANCZOS)
    gray = ImageOps.grayscale(bg)
    duo = ImageOps.colorize(gray, black=(3, 8, 18), white=(170, 225, 255), mid=(40, 90, 140))
    bg = Image.blend(bg, duo, 0.45).convert('RGBA')
    g = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(g)
    for x in range(W):
        gd.line([(x, 0), (x, H)], fill=int(235 * max(0, 1 - x / (W * 0.78)) ** 1.3))
    gb = Image.new('L', (W, H), 0); gbd = ImageDraw.Draw(gb)
    for y in range(H):
        gbd.line([(0, y), (W, y)], fill=int(220 * max(0, (y - H * 0.35) / (H * 0.65)) ** 1.5))
    shade = Image.new('RGBA', (W, H), NAVY + (255,))
    bg.paste(shade, (0, 0), ImageChops.lighter(g, gb))
    return bg

def glow_text(im, xy, text, f, fill=(235, 250, 255, 255), glow=CYAN, r=8):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text(xy, text, font=f, fill=glow + (200,))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r)))
    dr(im).text(xy, text, font=f, fill=fill)

def fit_text(d, text, f, maxw):
    if d.textlength(text, font=f) <= maxw: return text
    while text and d.textlength(text + '…', font=f) > maxw: text = text[:-1]
    return text.rstrip() + '…'

def logo_or_title(im, it, title, y_bottom):
    d = dr(im)
    logo = it.get('logo')
    if logo:
        try:
            lg = jf_img(logo)
            lg = lg.crop(lg.getbbox())
            k = min(470 / lg.width, 170 / lg.height); lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
            sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); a = lg.split()[3]
            blk = Image.new('RGBA', lg.size, (0, 0, 0, 255)); blk.putalpha(a)
            sh.alpha_composite(blk, (58, y_bottom - lg.height + 4)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
            im.alpha_composite(lg, (56, y_bottom - lg.height))
            return
        except Exception:
            pass
    f = RAJB(76)
    glow_text(im, (56, y_bottom - 80), fit_text(d, title.upper(), f, 820), f, r=6)

def progress(im, frac, label):
    d = dr(im)
    x0, x1, y = 58, W - 90, H - 58
    d.rounded_rectangle([x0, y, x1, y + 8], 4, fill=(255, 255, 255, 40))
    if frac:
        xe = x0 + int((x1 - x0) * frac)
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle([x0, y - 2, xe, y + 10], 6, fill=CYAN + (220,))
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
        d.rounded_rectangle([x0, y, xe, y + 8], 4, fill=CYAN + (255,))
    f = ORB(18); tw = d.textlength(label, font=f)
    d.text((x1 - tw, y - 32), label, font=f, fill=CYAN + (230,))

def via_skippy(go, pkg):
    # o Projectivy reescreve o pacote do intent do card; o app do canal recebe e repassa
    q = lambda x: urllib.parse.quote(x, safe='')
    return f'intent:#Intent;component=dev.skippy.channel/.Main;S.go={q(go)};S.pkg={pkg};end'

def jf_intent(it):
    """Card que toca direto: o app do canal (Main) abre o Jellyfin e pede o play ao servidor (jf:<id>:<segundos>).
    Série sem episódio escolhido toca o próximo a ver."""
    iid, off = it.get('key'), it.get('off') or 0
    if it.get('type') in ('show', 'season'):
        try:
            sh = jf.show(it.get('show') or iid) or {}
            nx = next((e for e in sh.get('eps', []) if e['key'] == sh.get('next')), None)
            if nx: iid, off = nx['key'], nx.get('off') or 0
        except Exception as e:
            print('jf intent', e, flush=True)
    return via_skippy(f'jf:{iid}:{max(0, off - 3) if off > 30 else 0}', jf.APP)

def card_episode(it, chip):
    bg = grade(jf_img(it['art']).resize((W, H)) if it.get('art') else Image.new('RGBA', (W, H), NAVY + (255,)))
    im = frame(bg, chip)
    logo_or_title(im, it, it['title'], H - 150)
    d = dr(im)
    if it['type'] == 'episode':
        sub = f"T{it.get('season') or '?'} · E{it.get('episode') or '?'}   {it.get('eptitle') or ''}"
    else:
        sub = str(it.get('year') or '')
    glow_text(im, (58, H - 132), fit_text(d, sub, RAJ(40), 600), RAJ(40), fill=(215, 240, 255, 255), r=4)
    if it.get('prog'):
        frac = it['prog']; label = f"{int(frac * 100)}%  //  FALTAM {max(1, it.get('left') or 1)} MIN"
    else:
        frac = 0; label = 'PRÓXIMO' if it['type'] == 'episode' else f"{it.get('dur') or 0} MIN"
    progress(im, frac, label)
    return im

COND = {'rainy': 'CHUVA', 'pouring': 'TEMPORAL', 'cloudy': 'NUBLADO', 'partlycloudy': 'PARCIALMENTE NUBLADO',
        'sunny': 'SOL', 'clear-night': 'CÉU LIMPO', 'fog': 'NEBLINA', 'windy': 'VENTO', 'lightning': 'RAIOS',
        'lightning-rainy': 'TEMPESTADE', 'snowy': 'NEVE', 'hail': 'GRANIZO', 'exceptional': 'ESTRANHO'}

# ---------- cérebro das frases (quips.py): contexto da casa com cache curto ----------
_ctx = {'t': 0, 'c': None}
def ctx():
    if not _ctx['c'] or time.time() - _ctx['t'] > 15:
        try:
            _ctx['c'] = quips.context(HASS, HASS_TOKEN, HOUSE); _ctx['t'] = time.time()
        except Exception as e:
            print('ctx', e, flush=True)
    return _ctx['c']

NODES = {d['ip']: d['room'] for d in HOUSE.get('devices', [])}   # quem pede define o cômodo das frases
DEVS = {d['room']: d for d in HOUSE.get('devices', [])}

def quip(where, node=None, lang='pt'):
    try:   # teste de layout: echo "frase" > data/force_quip.txt (apagar depois)
        t = open('/data/force_quip.txt').read().strip()
        if t: return {'text': t, 'mood': 'normal', 'where': where}
    except OSError:
        pass
    c = ctx()
    if not c: return {'text': 'No contact with the house. Either it is ignoring me, or Home Assistant is down.' if lang == 'en' else 'Sem contato com a casa. Ou ela me ignora, ou o Home Assistant caiu.', 'mood': 'alerta', 'where': where}
    return quips.pick(c, where, node, lang)

def circle_poster(u, d):
    """Pôster recortado em círculo (o lado curto do pôster vira o diâmetro)."""
    try:
        q = urllib.parse.parse_qs(u.split('?', 1)[1])
        p = jf_img(img_path(q['id'][0], q['t'][0], d, int(d * 1.5))).convert('RGB')
        p = ImageOps.fit(p, (d, d), Image.LANCZOS, centering=(0.5, 0.3))
    except Exception:
        p = Image.new('RGB', (d, d), NAVY)
    m = Image.new('L', (d * 4, d * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
    out = Image.new('RGBA', (d, d), (0, 0, 0, 0)); out.paste(p, (0, 0), m.resize((d, d), Image.LANCZOS))
    return out

img_path = jf.img

def card_lib(pw):
    feat = pw.get('now') or pw.get('next') or (pw.get('cont') or [None])[0] or (pw.get('new') or [None])[0]
    if not feat: raise ValueError('biblioteca vazia')
    try:
        bg = ImageOps.fit(jf_img(feat['art']).convert('RGB'), (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14))
    except Exception:
        bg = Image.new('RGB', (W, H), NAVY)
    bg = Image.blend(bg, ImageOps.colorize(ImageOps.grayscale(bg), black=(3, 8, 18), white=(120, 190, 230)), 0.5).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), NAVY + (150,)))
    lab = {'now': 'TOCANDO AGORA', 'next': 'PRÓXIMO EPISÓDIO', 'cont': 'CONTINUAR', 'new': 'CHEGOU NA BIBLIOTECA'}[feat['kind']]
    im = frame(bg, 'CINEMA // ' + lab)
    d = dr(im)
    # órbita: pôster redondo + anel de progresso + órbita tracejada
    cx, cy, R = 200, 290, 130
    ring = Image.new('RGBA', (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
    for a0 in range(0, 360, 12):
        rd.arc([cx - R - 34, cy - R - 34, cx + R + 34, cy + R + 34], a0, a0 + 5, fill=CYAN + (110,), width=2)
    rd.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], outline=(255, 255, 255, 40), width=8)
    if feat.get('prog'):
        rd.arc([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], -90, -90 + 360 * feat['prog'], fill=CYAN + (255,), width=8)
    im.alpha_composite(ring.filter(ImageFilter.GaussianBlur(5))); im.alpha_composite(ring)
    im.alpha_composite(circle_poster(feat.get('poster') or '', 2 * R), (cx - R, cy - R))
    if feat.get('prog'):
        t = f"{int(feat['prog'] * 100)}%"; f = ORB(22); tw = d.textlength(t, font=f)
        d.rounded_rectangle([cx - tw / 2 - 14, cy + R - 6, cx + tw / 2 + 14, cy + R + 30], 16, fill=NAVY + (230,), outline=CYAN + (200,), width=2)
        d.text((cx - tw / 2, cy + R - 2), t, font=f, fill=CYAN + (255,))
    x = 400
    glow_text(im, (x, 110), fit_text(d, feat['show'] or '', RAJB(58), 520), RAJB(58), r=6)
    d.text((x, 182), fit_text(d, feat['sub'] or '', RAJ(32), 520), font=RAJ(32), fill=(210, 236, 255, 255))
    if feat.get('left'):
        d.text((x, 226), f"FALTAM {feat['left']} MIN", font=ORB(20), fill=CYAN + (230,))
    y = 290
    news = [n for n in pw.get('new', []) if n['key'] != feat['key']][:2]
    if news:
        d.text((x, y), 'CHEGOU', font=ORB(17), fill=CYAN + (200,))
        d.text((x + 110, y - 4), fit_text(d, '  ·  '.join(n['show'] for n in news), RAJ(28), 420), font=RAJ(28), fill=(225, 242, 255, 255))
        y += 50
    wk = pw.get('week')
    if wk:
        d.text((x, y), 'SEMANA', font=ORB(17), fill=CYAN + (200,))
        sw = f"{wk['eps']} episódio{'s' if wk['eps'] != 1 else ''}  ·  {wk['movies']} filme{'s' if wk['movies'] != 1 else ''}"
        d.text((x + 110, y - 4), sw, font=RAJ(28), fill=(225, 242, 255, 255))
        y += 50
        if wk.get('top') and wk.get('top_n', 0) >= 2:
            d.text((x, y), fit_text(d, f"Maratona: {wk['top']}, {wk['top_n']} ep. Eu vi. Eu julguei.", RAJ(26), 520), font=RAJ(26), fill=(185, 215, 240, 235))
    d.text((x, H - 66), 'OK PARA ASSISTIR', font=ORB(16), fill=CYAN + (180,))
    return im, feat

def card_quote(q):
    wall = Image.open(WALL).convert('RGB')
    bg = wall.crop((300, 500, 300 + 2200, 500 + 1238)).resize((W, H), Image.LANCZOS).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), NAVY + (150,)))
    col = MOOD.get(q['mood'], CYAN)
    im = frame(bg, {'alerta': 'ALERTA // SKIPPY', 'rara': 'RARA // SKIPPY'}.get(q['mood'], 'SKIPPY DIZ'), col)
    d = dr(im)
    glow_text(im, (40, 50), '“', RAJB(200), fill=col + (255,), glow=col, r=14)
    txt = q['text']
    for size in (52, 46, 40, 35, 31):
        f = RAJB(size); lines, cur = [], ''
        for w_ in txt.split():
            if d.textlength((cur + ' ' + w_).strip(), font=f) > 800 and cur: lines.append(cur); cur = w_
            else: cur = (cur + ' ' + w_).strip()
        lines.append(cur)
        if len(lines) * (size + 10) <= 300: break
    lh = f.size + 10; y0 = 120 + (300 - lh * len(lines)) // 2
    tcol = (255, 225, 228, 255) if q['mood'] == 'alerta' else (255, 236, 190, 255) if q['mood'] == 'rara' else (235, 250, 255, 255)
    for i, ln in enumerate(lines):
        glow_text(im, (90, y0 + i * lh), ln, f, fill=tcol, glow=col, r=5)
    d.text((90, H - 70), 'SKIPPY  //  ELDER AI  //  ' + DEVS.get('sala', {}).get('bridge', 'BRIDGE 01'), font=ORB(18), fill=col + (190,))
    return im

def card_status():
    q = quip('card')
    wall = Image.open(WALL).convert('RGB')
    bg = wall.crop((1500, 60, 1500 + 2200, 60 + 1238)).resize((W, H), Image.LANCZOS).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), NAVY + (120,)))
    col = MOOD.get(q['mood'], CYAN)
    im = frame(bg, {'alerta': 'ALERTA // SKIPPY', 'rara': 'RARA // SKIPPY'}.get(q['mood'], 'PONTE // SALA'), col)
    d = dr(im)
    CL = HOUSE['climate']
    t = hass(CL['indoor_temp'])['state']; u = hass(CL['indoor_hum'])['state']
    tr = hass(CL['outdoor_temp'])['state']; ur = hass(CL['outdoor_hum'])['state']
    w = hass(CL['weather'])
    def num(x):
        try: return f'{float(x):.1f}'.replace('.', ',')
        except Exception: return '--'
    glow_text(im, (56, 110), num(t) + '°', RAJB(190), r=12)
    d.text((62, 330), f'UMIDADE {num(u)}%', font=ORB(24), fill=CYAN + (230,))
    x = 560
    d.line([(x - 40, 120), (x - 40, 400)], fill=CYAN + (90,), width=2)
    d.text((x, 118), 'LÁ FORA', font=ORB(20), fill=CYAN + (200,))
    glow_text(im, (x, 140), num(tr) + '°', RAJB(110), r=8)
    d.text((x, 270), f'{num(ur)}% UMID.', font=RAJ(34), fill=(215, 240, 255, 255))
    cond = COND.get(w['state'], w['state'].upper())
    d.text((x, 315), fit_text(d, cond, ORB(24), 360), font=ORB(24), fill=(235, 250, 255, 255))
    # frase inteira em até duas linhas: encolhe a fonte antes de cortar
    def wrap(f):
        lines, cur = [], ''
        for w_ in ('“' + q['text'] + '”').split():
            if d.textlength((cur + ' ' + w_).strip(), font=f) > 850 and cur: lines.append(cur); cur = w_
            else: cur = (cur + ' ' + w_).strip()
        return lines + [cur]
    for size in (30, 27, 24, 21):
        qf = RAJ(size); lines = wrap(qf)
        if len(lines) <= 2: break
    if len(lines) > 2: lines = [lines[0], fit_text(d, ' '.join(lines[1:]), qf, 850)]
    tcol = (255, 205, 205, 245) if q['mood'] == 'alerta' else (255, 228, 170, 245) if q['mood'] == 'rara' else (200, 230, 255, 235)
    lh = qf.size + 4
    for i, ln in enumerate(lines):
        d.text((58, H - 60 - lh * len(lines) + i * lh), ln, font=qf, fill=tcol)
    d.text((58, H - 50), 'SKIPPY  //  ELDER AI', font=ORB(16), fill=col + (170,))
    return im

# ---------- luzes (lista branca: o painel só alcança estes 4 grupos) ----------
LIGHTS = [{'id': l['id'], 'name': l['name'], 'ents': l['entities'], 'dim': bool(l.get('dimmable'))} for l in HOUSE['lights']]
LMAP = {l['id']: l for l in LIGHTS}
GO2RTC = os.environ.get('GO2RTC_URL', HOUSE['camera']['go2rtc'])
CAM = HOUSE['camera']

def hass_call(domain, service, data):
    req = urllib.request.Request(f'{HASS}/api/services/{domain}/{service}', data=json.dumps(data).encode(), method='POST',
                                 headers={'Authorization': f'Bearer {HASS_TOKEN}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status

def lights_state():
    out = []
    for l in LIGHTS:
        st = [hass(e) for e in l['ents']]
        on = any(x['state'] == 'on' for x in st)
        bri = st[0]['attributes'].get('brightness') if l.get('dim') else None
        out.append({'id': l['id'], 'name': l['name'], 'on': on, 'dim': bool(l.get('dim')),
                    'bri': round((bri or 0) * 100 / 255) if on and bri is not None else (100 if on else 0),
                    'ok': all(x['state'] in ('on', 'off') for x in st)})
    return out

def light_action(lid, action, value=None):
    l = LMAP[lid]
    if action == 'toggle':
        on = any(hass(e)['state'] == 'on' for e in l['ents'])
        action = 'off' if on else 'on'
    if action == 'on':
        hass_call('light', 'turn_on', {'entity_id': l['ents']})
    elif action == 'off':
        hass_call('light', 'turn_off', {'entity_id': l['ents']})
    elif action == 'set' and l.get('dim'):
        v = max(1, min(100, int(value)))
        hass_call('light', 'turn_on', {'entity_id': l['ents'], 'brightness_pct': v, 'transition': 0.4})
    else:
        raise ValueError('acao')

DEMO = '/data/demo_blur'   # existe = modo demo: câmera borrada em tudo que a home mostra (prints/vídeo do README)

def cam_frame():
    im = Image.open(io.BytesIO(get(f'{GO2RTC}/api/frame.jpeg?src={CAM["stream"]}', timeout=20))).convert('RGB')
    return im.resize((im.width // 4, im.height // 4)).filter(ImageFilter.GaussianBlur(6)).resize(im.size, Image.LANCZOS) if os.path.exists(DEMO) else im

def card_camera(bare=False):
    if bare:   # só o HUD, foto transparente: a home do Shield põe o quadro ao vivo do go2rtc por baixo
        bg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    else:
        bg = ImageOps.fit(cam_frame(), (W, H), Image.LANCZOS)
        bg = Image.blend(bg, ImageOps.colorize(ImageOps.grayscale(bg), black=(3, 8, 18), white=(190, 235, 255)), 0.25).convert('RGBA')
    sh = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sh)
    for y in range(H):
        sd.line([(0, y), (W, y)], fill=int(210 * max(0, (y - H * 0.5) / (H * 0.5)) ** 1.4))
    bg.paste(Image.new('RGBA', (W, H), NAVY + (255,)), (0, 0), sh)
    c = ctx() or {}
    mm = c.get('motion_min')
    m1 = c.get('motion_1h') or 0
    mov = (c.get('motion_on') or (mm is not None and mm < 3)) and m1 < CAM.get('windy_per_hour', 15)   # com ventania não é alerta (ver quips.py)
    im = frame(bg, 'MOVIMENTO // ' + CAM['label'] if mov else 'AO VIVO // ' + CAM['label'], MOOD['alerta'] if mov else None)
    d = dr(im)
    d.ellipse([W - 92, 34, W - 66, 60], fill=(255, 70, 70, 255))
    if mov:
        d.rectangle([0, 92, W, 150], fill=(160, 20, 30, 190))
        d.text((58, 100), 'MOVIMENTO // ' + CAM['label'] + ' ' + ('AGORA' if c.get('motion_on') or mm < 1 else f'HÁ {int(mm)} MIN'), font=ORB(30), fill=(255, 235, 235, 255))
    elif mm is not None:
        lab = f'último movimento {quips._min(mm)}' + (f' · {m1}/h' if m1 else '')
        f_ = RAJ(26); tw = d.textlength(lab, font=f_)
        d.rounded_rectangle([W - 60 - tw - 24, 86, W - 60, 126], 8, fill=NAVY + (200,))
        d.text((W - 60 - tw - 12, 89), lab, font=f_, fill=(200, 230, 255, 235))
    glow_text(im, (56, H - 170), CAM['title'].upper(), RAJB(76), r=6)
    d.text((58, H - 88), 'OK para abrir ao vivo // ' + __import__('datetime').datetime.now(quips.TZ).strftime('%H:%M'), font=ORB(20), fill=CYAN + (230,))
    return im

def bulb(d, x, y, on, s=1.0):
    col = CYAN + (255,) if on else (90, 120, 150, 255)
    d.ellipse([x, y, x + 64 * s, y + 64 * s], outline=col, width=int(5 * s))
    d.rectangle([x + 20 * s, y + 66 * s, x + 44 * s, y + 80 * s], fill=col)
    if on:
        for ax, ay, bx, by in [(-26, 32, -12, 32), (76, 32, 90, 32), (32, -26, 32, -12), (-12, -10, -2, 0), (66, 0, 76, -10)]:
            d.line([(x + ax * s, y + ay * s), (x + bx * s, y + by * s)], fill=col, width=int(4 * s))

def card_lights(st):
    wall = Image.open(WALL).convert('RGB')
    bg = wall.crop((200, 900, 200 + 2200, 900 + 1238)).resize((W, H), Image.LANCZOS).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), NAVY + (150,)))
    im = frame(bg, 'LUZES DA CASA')
    d = dr(im)
    for i, l in enumerate(st):
        x = 60 + i * 215; y = 130
        if l['on']:
            g = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x + 20, y, x + 150, y + 130], fill=CYAN + (110,))
            im.alpha_composite(g.filter(ImageFilter.GaussianBlur(28)))
        bulb(d, x + 52, y + 20, l['on'], 1.0)
        f = ORB(26); tw = d.textlength(l['name'].upper(), font=f)
        d.text((x + 85 - tw / 2, y + 150), l['name'].upper(), font=f, fill=(235, 250, 255, 255) if l['on'] else (130, 160, 190, 255))
        lab = (f"{l['bri']}%" if l['dim'] and l['on'] else ('LIGADA' if l['on'] else 'DESLIGADA')) if l['ok'] else 'SEM SINAL'
        f2 = RAJB(34); tw = d.textlength(lab, font=f2)
        d.text((x + 85 - tw / 2, y + 192), lab, font=f2, fill=CYAN + (255,) if l['on'] else (110, 140, 170, 255))
    d.text((58, H - 88), 'OK para o painel // dimmer da sala no painel', font=ORB(20), fill=CYAN + (220,))
    return im

# ---------- energia (painel solar; entidades em house.json → energy) ----------
EN = HOUSE.get('energy', {})

def energy_state():
    def num(k):
        e = EN.get(k)
        if not e: return None
        try: return float(hass(e)['state'])
        except Exception: return None
    cs = hass(EN['cycle_start'])['state'] if EN.get('cycle_start') else None
    return {'now': num('solar_now'), 'today': num('solar_today'), 'yday': num('solar_yesterday'),
            'month': num('solar_month'), 'cycle': num('cycle_balance'), 'cycle_start': cs if cs and cs[:2] == '20' else None}

def br(x, nd=1):
    return '--' if x is None else f'{x:.{nd}f}'.replace('.', ',')

def card_energy(e, bare=False):
    wall = Image.open(WALL).convert('RGB')
    bg = wall.crop((1100, 700, 1100 + 2200, 700 + 1238)).resize((W, H), Image.LANCZOS).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), NAVY + (165,)))
    GOLD = (255, 200, 80)
    im = frame(bg, 'ENERGIA // SOLAR')
    d = dr(im)
    now = e['now']; peak = float(EN.get('peak_kw', 5))
    frac = 0 if now is None else max(0.0, min(1.0, now / peak))
    sol = now is not None and now >= 0.05
    if not bare:
        # reator: arco de 240° com o kW de agora
        cx, cy, R = 225, 285, 150
        box = [cx - R, cy - R, cx + R, cy + R]
        d.arc(box, 150, 390, fill=(40, 70, 100, 255), width=22)
        for i in range(25):   # marcas
            a = __import__('math').radians(150 + i * 10)
            r1, r2 = R + 18, R + (30 if i % 6 == 0 else 24)
            m = __import__('math')
            d.line([(cx + r1 * m.cos(a), cy + r1 * m.sin(a)), (cx + r2 * m.cos(a), cy + r2 * m.sin(a))], fill=CYAN + (120,), width=2)
        if frac > 0.005:
            g = Image.new('RGBA', im.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).arc(box, 150, 150 + 240 * frac, fill=GOLD + (220,), width=34)
            im.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
            d.arc(box, 150, 150 + 240 * frac, fill=GOLD + (255,), width=22)
        big = br(now, 2 if now is not None and now < 1 else 1)
        f = RAJB(112); tw = d.textlength(big, font=f)
        glow_text(im, (cx - tw / 2, cy - 92), big, f, glow=GOLD if sol else CYAN, r=10)
        lab = 'kW AGORA' if sol else ('PAINEL DORMINDO' if now is not None else 'SEM SINAL')
        f2 = ORB(20); tw = d.textlength(lab, font=f2)
        d.text((cx - tw / 2, cy + 40), lab, font=f2, fill=(GOLD if sol else CYAN) + (230,))
    # direita: hoje x ontem, mês, ciclo
    x = 470
    d.line([(x - 30, 110), (x - 30, 430)], fill=CYAN + (90,), width=2)
    d.text((x, 104), 'GEROU HOJE', font=ORB(20), fill=CYAN + (200,))
    if not bare:
        glow_text(im, (x, 122), br(e['today']), RAJB(104), r=8)
        tw = d.textlength(br(e['today']), font=RAJB(104))
        d.text((x + tw + 12, 178), 'kWh', font=RAJ(40), fill=(215, 240, 255, 255))
    mx = max(e['today'] or 0, e['yday'] or 0, 0.1); bw = 300
    for i, (nm, v, col) in enumerate((('HOJE', e['today'], GOLD), ('ONTEM', e['yday'], (120, 160, 200)))):
        y = 262 + i * 38
        d.text((x, y - 4), nm, font=ORB(16), fill=(200, 225, 245, 230))
        if bare: continue
        d.rounded_rectangle([x + 92, y, x + 92 + bw, y + 16], 8, fill=(30, 55, 85, 255))
        if v: d.rounded_rectangle([x + 92, y, x + 92 + max(16, bw * v / mx), y + 16], 8, fill=col + (255,))
        d.text((x + 102 + bw, y - 8), br(v), font=RAJB(28), fill=(235, 250, 255, 255))
    y = 352
    d.text((x, y), f'MÊS  {br(e["month"], 0)} kWh', font=RAJB(34), fill=(235, 250, 255, 255))
    cyc = e['cycle']
    if cyc is not None:
        ds = ''
        if e.get('cycle_start'):
            ds = '  //  DESDE ' + '/'.join(reversed(e['cycle_start'][:10].split('-')[1:]))
        word = 'SOBRANDO' if cyc >= 0 else 'FALTANDO'
        d.text((x, y + 46), f'SALDO DESDE A ÚLTIMA LEITURA REAL' if not ds else f'SALDO{ds}  //  LEITURA REAL', font=ORB(16), fill=CYAN + (200,))
        d.text((x, y + 66), f'{word} {br(abs(cyc), 0)} kWh', font=RAJB(34), fill=(GOLD if cyc >= 0 else (255, 110, 120)) + (255,))
    d.text((58, H - 70), 'OK para o painel de energia', font=ORB(18), fill=CYAN + (220,))
    return im

def backdrop(it):
    # fundo do "modo cinema" da home: arte da série/filme pelo proxy /img
    a = it.get('art') or ''
    return PUBLIC + a.replace('w=1280', 'w=800').replace('h=720', 'h=450') if a else ''

# ---------- páginas /tempo e /energia (abertas pela Activity Page a partir dos cards) ----------
def hass_post(path, body, timeout=15):
    req = urllib.request.Request(f'{HASS}{path}', data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': f'Bearer {HASS_TOKEN}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def hass_hist(entity, start_utc, end_utc=None):
    q = urllib.parse.urlencode({'filter_entity_id': entity, 'minimal_response': '', 'no_attributes': '', **({'end_time': end_utc} if end_utc else {})})
    j = json.loads(get(f'{HASS}/api/history/period/{start_utc}?{q}', {'Authorization': f'Bearer {HASS_TOKEN}'}, 20))
    return j[0] if j else []

_pc = {}
def cached(key, ttl, fn):
    v = _pc.get(key)
    if v and time.time() - v[0] < ttl: return v[1]
    val = fn(); _pc[key] = (time.time(), val); return val

def tempo_data():
    def build():
        CL = HOUSE['climate']; W_ = CL['weather']
        def fc(t):
            try: return hass_post('/api/services/weather/get_forecasts?return_response', {'entity_id': W_, 'type': t})['service_response'][W_]['forecast']
            except Exception as e: print('forecast', t, e, flush=True); return []
        w = hass(W_); a = w.get('attributes', {})
        def num(e):
            try: return float(hass(e)['state'])
            except Exception: return None
        ch = hass('sensor.chuva_poa')
        sun = hass('sun.sun').get('attributes', {})
        return {'location': CL.get('location'), 'cond': w.get('state'), 'cond_pt': COND.get(w.get('state'), (w.get('state') or '').upper()),
                'attr': {k: a.get(k) for k in ('temperature', 'humidity', 'wind_speed', 'wind_bearing', 'uv_index', 'pressure', 'cloud_coverage', 'dew_point')},
                't_rua': num(CL['outdoor_temp']), 'u_rua': num(CL['outdoor_hum']), 't_sala': num(CL['indoor_temp']), 'u_sala': num(CL['indoor_hum']),
                'sunrise': sun.get('next_rising'), 'sunset': sun.get('next_setting'), 'sun_up': hass('sun.sun').get('state') == 'above_horizon',
                'daily': fc('daily')[:7], 'hourly': fc('hourly')[:25],
                'chuva': {'pct': ch.get('state'), **{k: ch.get('attributes', {}).get(k) for k in ('dias', 'proximas_24h_3h', 'radar', 'atualizado')}}}
    return cached('tempo', 300, build)

def energia_data():
    from datetime import datetime, timedelta, timezone
    e = energy_state()
    def curve():
        now = datetime.now(quips.TZ); mid = now.replace(hour=0, minute=0, second=0, microsecond=0)
        pts = []
        for x in hass_hist(EN['solar_now'], mid.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')):
            try: pts.append([datetime.fromisoformat(x['last_changed']).astimezone(quips.TZ).timestamp(), float(x['state'])])
            except Exception: pass
        b = {}   # balde de 10 min, média
        for t, v in pts: b.setdefault(int(t // 600) * 600, []).append(v)
        cur = [[t, round(sum(v) / len(v), 3)] for t, v in sorted(b.items())]
        days = {}
        start = (mid - timedelta(days=7)).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        for x in hass_hist(EN['solar_today'], start, datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')):   # sem end_time o HASS corta em 24 h
            try:
                d = datetime.fromisoformat(x['last_changed']).astimezone(quips.TZ).strftime('%Y-%m-%d'); v = float(x['state'])
                days[d] = max(days.get(d, 0), v)
            except Exception: pass
        return {'curve': cur, 'days': sorted(days.items())[-7:]}
    return {**e, **cached('energia_hist', 120, curve), 'peak': float(EN.get('peak_kw', 5))}

# ---------- tela CASA da Central (/casa): um JSON com tudo que a casa está fazendo agora ----------
CASA = HOUSE.get('casa', {})
def fresh(x, sec):
    from datetime import datetime, timezone
    try: return x.get('state') == 'on' and (datetime.now(timezone.utc) - datetime.fromisoformat(x['last_changed'])).total_seconds() < sec
    except Exception: return False
def casa_data():
    def build():
        from concurrent.futures import ThreadPoolExecutor
        ents = {CASA.get('consumo'), CASA.get('rede'), CASA.get('person'), CAM.get('motion_entity')}
        ents |= {d['entity'] for d in CASA.get('doors', [])} | {l['entity'] for l in CASA.get('loads', [])}
        for a in CASA.get('ac', []): ents |= {a.get('power'), a.get('climate')}
        ents.discard(None)
        with ThreadPoolExecutor(12) as ex: st = dict(zip(ents, ex.map(hass, ents)))
        def num(e):
            try: return float(st[e]['state'])
            except Exception: return None
        doors = [{'name': d['name'], 'open': st[d['entity']]['state'] == 'on', 'ok': st[d['entity']]['state'] in ('on', 'off')} for d in CASA.get('doors', [])]
        acs = []
        for a in CASA.get('ac', []):
            w = num(a['power']) if a.get('power') else None
            cl = st.get(a.get('climate'), {}) if a.get('climate') else {}
            on = (cl.get('state') not in (None, 'off', 'unavailable', 'unknown')) if a.get('climate') else (w or 0) >= a.get('on_w', 40)
            acs.append({'name': a['name'], 'on': bool(on), 'w': w, 'mode': cl.get('state'), 'target': (cl.get('attributes') or {}).get('temperature')})
        loads = sorted([{'name': l['name'], 'w': num(l['entity'])} for l in CASA.get('loads', []) if (num(l['entity']) or 0) >= 1],
                       key=lambda x: -x['w'])
        try: t = tempo_data()
        except Exception: t = {}
        d0 = (t.get('daily') or [{}])[0]; d1 = (t.get('daily') or [{}, {}])[1] if len(t.get('daily') or []) > 1 else {}
        return {'energy': energy_state(), 'consumo': num(CASA.get('consumo')), 'rede': num(CASA.get('rede')),
                # a detecção de pessoa da Tapo às vezes trava em "on" por dias: só vale se mudou há menos de 3 min
                'person': fresh(st.get(CASA.get('person'), {}), 180), 'motion': fresh(st.get(CAM.get('motion_entity'), {}), 180),
                'doors': doors, 'ac': acs, 'loads': loads, 'lights': lights_state(), 'peak': float(EN.get('peak_kw', 5)),
                'tempo': {'cond': t.get('cond'), 'cond_pt': t.get('cond_pt'), 't_rua': t.get('t_rua'), 'u_rua': t.get('u_rua'), 't_sala': t.get('t_sala'),
                          'u_sala': t.get('u_sala'), 'max': d0.get('temperature'), 'min': d0.get('templow'), 'sun_up': t.get('sun_up'),
                          'amanha': {'cond': d1.get('condition'), 'mm': d1.get('precipitation'), 'max': d1.get('temperature')}},
                'cam': {'snap': f"{GO2RTC}/api/frame.jpeg?src={CAM['stream']}", 'label': CAM.get('label', 'PÁTIO')}, 'at': int(time.time())}
    return cached('casa', 4, build)

def page_intent(path):
    return f'intent:#Intent;component=dev.skippy.channel/.Page;S.path={path};end'

def ponte_intent(focus):
    return f'intent:#Intent;component=dev.skippy.channel/.Ponte;S.focus={focus};end'

state = {'t': 0, 'feed': None}
lock = threading.Lock()

def render():
    ts = int(time.time())
    cards = []
    def save(im, name):
        fn = f'{name}-{ts}.png'; im.save(f'{OUT}/{fn}', optimize=True); return f'{PUBLIC}/c/{fn}'
    try:
        cards.append({'id': 'status', 'title': 'Ponte · Sala', 'desc': 'OK para a previsão do tempo e o radar', 'img': save(card_status(), 'status'),
                      'intent': ponte_intent('luzes'), 'go': page_intent('/tempo')})
    except Exception as e:
        print('status', e, flush=True)
    try:
        q = quip('card', 'sala')
        state['quote_sala'] = {'id': 'quote', 'title': 'Skippy diz', 'desc': q['text'][:90], 'img': save(card_quote(q), 'quote'),
                               'intent': ponte_intent('luzes')}
    except Exception as e:
        print('quote', e, flush=True)
    try:
        pw = jf.widget()
        im_, feat = card_lib(pw)
        state['orbita_sala'] = {'id': 'plexorb', 'title': feat['show'], 'desc': feat['sub'], 'img': save(im_, 'plexorb'),
                              'intent': jf_intent(feat)}
    except Exception as e:
        print('orbita', e, flush=True)
    try:
        cards.append({'id': 'camera', 'title': CAM['title'], 'desc': 'Ao vivo · OK para abrir', 'img': save(card_camera(), 'camera'),
                      'live': {'kind': 'cam', 'over': save(card_camera(True), 'camover'), 'snap': f"{PUBLIC}/camblur.jpg?x=1" if os.path.exists(DEMO) else f"{GO2RTC}/api/frame.jpeg?src={CAM['stream']}"},
                      'intent': ponte_intent('camera')})
    except Exception as e:
        print('camera', e, flush=True)
    try:
        st = lights_state()
        acesas = [l['name'] for l in st if l['on']]
        cards.append({'id': 'luzes', 'title': 'Luzes da casa', 'desc': ('Acesas: ' + ', '.join(acesas)) if acesas else 'Tudo apagado',
                      'img': save(card_lights(st), 'luzes'), 'intent': ponte_intent('luzes')})
    except Exception as e:
        print('luzes', e, flush=True)
    if EN.get('solar_now'):
        try:
            en = energy_state()
            cards.append({'id': 'energia', 'title': 'Energia · Painel solar',
                          'desc': f"Gerou {br(en['today'])} kWh hoje · agora {br(en['now'], 2)} kW",
                          'img': save(card_energy(en), 'energia'), 'intent': page_intent('/energia'),
                          'live': {'kind': 'energy', 'over': save(card_energy(en, True), 'enover'), 'peak': float(EN.get('peak_kw', 5)),
                                   **{k: en[k] for k in ('now', 'today', 'yday')}}})
        except Exception as e:
            print('energia', e, flush=True)
    try:
        lib = jf.library()
        for m in lib['cont'][:7]:
            try:
                ep = f"T{m.get('season') or '?'} · E{m.get('episode') or '?'} — {m.get('eptitle') or ''}" if m['type'] == 'episode' else str(m.get('year') or '')
                cards.append({'id': 'cw' + m['key'], 'title': m['title'], 'desc': ep, 'art': backdrop(m),
                              'img': save(card_episode(m, 'CONTINUAR'), 'cw' + m['key']), 'intent': jf_intent(m)})
            except Exception as e:
                print('cw', m.get('title'), e, flush=True)
        for m in [x for x in lib['recent'] if x['type'] == 'movie'][:3]:
            try:
                cards.append({'id': 'new' + m['key'], 'title': m['title'], 'art': backdrop(m),
                              'desc': f"Filme novo · {m.get('year') or ''} · {m.get('dur') or 0} min",
                              'img': save(card_episode(m, 'FILME NOVO'), 'new' + m['key']), 'intent': jf_intent(m)})
            except Exception as e:
                print('new', m.get('title'), e, flush=True)
    except Exception as e:
        print('biblioteca', e, flush=True)
    for f in os.listdir(OUT):  # limpa render antigo
        if not f.endswith(f'-{ts}.png') and os.path.getmtime(f'{OUT}/{f}') < time.time() - 3600:
            os.remove(f'{OUT}/{f}')
    return {'channel': 'Skippy', 'generated': ts, 'cards': cards}

def refresher():
    # renderiza em segundo plano: o feed nunca espera os ~16 s de um render frio
    while True:
        try:
            f = render()
            with lock:
                state['feed'] = f; state['t'] = time.time()
        except Exception as e:
            print('refresh', e, flush=True)
        sig0 = alert_sig()
        for i in range(TTL):
            time.sleep(1)
            if state['t'] == 0: break   # ação numa luz pede redesenho já
            if i % 20 == 19 and alert_sig() != sig0: break   # movimento/porta mudou: cards de alerta já

def alert_sig():
    c = ctx() or {}
    mm = c.get('motion_min')
    return (bool((c.get('motion_on') or (mm is not None and mm < 3)) and (c.get('motion_1h') or 0) < CAM.get('windy_per_hour', 15)), bool(c.get('door_open')),
            tuple(sorted((c.get('lights') or {}).items())))   # luz mudou: card de luzes redesenha em até ~20 s

def feed():
    for _ in range(60):   # só no primeiro boot do container espera o primeiro render
        with lock:
            if state['feed']: return state['feed']
        time.sleep(0.5)
    return {'channel': 'Skippy', 'generated': 0, 'cards': []}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/feed.json':
            f = feed(); node = NODES.get(self.client_address[0])
            if node == 'sala' and 'home=1' not in self.path:   # Projectivy: fala e órbita viram cards (a home própria mostra ao vivo)
                extra = [c for c in (state.get('quote_sala'), state.get('orbita_sala')) if c]
                f = dict(f, cards=extra + f['cards'])
            # sala com home própria: energia no lugar das luzes (luzes seguem no painel Ponte); resto: sem energia
            swap = node == 'sala' and 'home=1' in self.path and any(c['id'] == 'energia' for c in f['cards'])
            f = dict(f, cards=[c for c in f['cards'] if c['id'] != ('luzes' if swap else 'energia')])
            body = json.dumps(f, ensure_ascii=False).encode(); ct = 'application/json'
        elif p.startswith('/c/') and '/' not in p[3:] and os.path.exists(OUT + '/' + p[3:]):
            body = open(OUT + '/' + p[3:], 'rb').read(); ct = 'image/png'
        elif p == '/camblur.jpg' and os.path.exists(DEMO):
            b = io.BytesIO(); cam_frame().save(b, 'JPEG', quality=80); body = b.getvalue(); ct = 'image/jpeg'
        elif p in ('/tempo', '/energia'):
            body = open(APPD + p + '.html', encoding='utf-8').read().encode(); ct = 'text/html; charset=utf-8'
        elif p == '/api/tempo':
            body = json.dumps(tempo_data(), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/energia':
            body = json.dumps(energia_data(), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/health':
            body = b'ok'; ct = 'text/plain'
        elif p == '/ponte':
            dev = DEVS.get(NODES.get(self.client_address[0]), next(iter(DEVS.values()), {}))
            cfg = {'go2rtc': GO2RTC, 'stream': CAM['stream'], 'cam_label': CAM['label'],
                   'node': f"{dev.get('bridge', 'BRIDGE')} · {dev.get('label', '')} · NODE {dev.get('ip', '')}"}
            body = open(APPD + '/ponte.html', encoding='utf-8').read().replace('/*__CFG__*/{}', json.dumps(cfg, ensure_ascii=False)).encode()
            ct = 'text/html; charset=utf-8'
        elif p in ('/static/wallpaper.jpg', '/static/Orbitron.ttf', '/static/Rajdhani-SemiBold.ttf', '/static/Rajdhani-Bold.ttf'):
            n = p.split('/')[-1]
            body = open(WALL if n == 'wallpaper.jpg' else F + n, 'rb').read()
            ct = 'image/jpeg' if n.endswith('jpg') else 'font/ttf'
        elif p == '/static/video-rtc.js':
            # player do go2rtc servido daqui: import de módulo de outra origem é barrado por CORS
            body = get(f'{GO2RTC}/video-rtc.js'); ct = 'text/javascript'
        elif p in ('/api/midia', '/api/plex'):   # /api/plex: nome antigo, o APK de antes de 20/12/2026 ainda chama
            v = dict(jf.widget())
            for k in ('now', 'next'):
                if v.get(k): v[k] = dict(v[k], open=jf_intent(v[k]))
            v['cont'] = [dict(x, open=jf_intent(x)) for x in v['cont']]
            v['new'] = [dict(x, open=jf_intent(x)) for x in v['new']]
            body = json.dumps(v, ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/hub':
            cfg = {'node': NODES.get(self.client_address[0]) or '', 'music': music.cfg(NODES.get(self.client_address[0]) or ''), 'arr': arr.cfg()}
            body = open(APPD + '/hub.html', encoding='utf-8').read().replace('/*__CFG__*/{}', json.dumps(cfg)).encode()
            ct = 'text/html; charset=utf-8'
        elif p in ('/api/hub/lib', '/api/hub/plex'):   # /api/hub/plex: página da Central carregada antes de 20/12/2026
            body = json.dumps(jf.library(), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/hub/play':   # a Central (ou o card) já abriu o app do Jellyfin; o servidor manda tocar nele
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            try: off = int(q.get('off', ['0'])[0] or 0)
            except ValueError: off = 0
            v = jf.play(q.get('id', [''])[0], off, self.client_address[0])
            print('play', self.client_address[0], v, flush=True)
            body = json.dumps(v, ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/hub/show':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            v = jf.show(q.get('key', [''])[0])
            if v is None: return self.reply(404, b'{}', 'application/json')
            body = json.dumps(v, ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/hub/search':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            body = json.dumps(hub.yt_search(q.get('q', [''])[0]), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/hub/trailer':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            body = json.dumps(jf.trailer(q.get('key', [''])[0], hub.YT_COOKIES)).encode(); ct = 'application/json'
        elif p == '/casa':
            body = open(APPD + '/casa.html', encoding='utf-8').read().encode(); ct = 'text/html; charset=utf-8'
        elif p == '/i18n.js':   # idioma das telas fora da Central + nomes da casa em inglês (house.json → names_en)
            body = open(APPD + '/i18n.js', encoding='utf-8').read().replace('/*__NAMES__*/{}', json.dumps(HOUSE.get('names_en') or {}, ensure_ascii=False)).encode(); ct = 'text/javascript; charset=utf-8'
        elif p == '/api/casa':
            body = json.dumps(casa_data(), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/pausa':   # painel geek por cima do player pausado (Pausa.java no Shield)
            body = open(APPD + '/pausa.html', encoding='utf-8').read().encode(); ct = 'text/html; charset=utf-8'
        elif p == '/api/hub/pausa':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            ip = q.get('ip', [self.client_address[0]])[0]
            try:
                if q.get('leve'):   # o Shield pergunta a cada 1,5 s com o Jellyfin na frente: só o estado, sem montar o painel
                    ss = [x for x in jf.sessions() if x.get('NowPlayingItem') and (x.get('RemoteEndPoint') or '').split(':')[0] == ip]
                    v = {'p': bool(ss and (ss[0].get('PlayState') or {}).get('IsPaused'))}
                else: v = jf.pausa(ip, q.get('lang', ['pt'])[0])
            except Exception as e: v = {'ok': False, 'erro': type(e).__name__}
            body = json.dumps(v, ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/dream' and music.descanso(self.client_address[0]):
            self.send_response(302); self.send_header('Location', music.descanso(self.client_address[0])); self.send_header('Content-Length', '0'); self.send_header('Cache-Control', 'no-store'); return self.end_headers()
        elif p == '/dream':
            body = open(APPD + '/dream.html', encoding='utf-8').read().encode(); ct = 'text/html; charset=utf-8'
        elif p == '/api/hub/client':   # a Central conta a versão do app do Jellyfin instalada (vigia: sem app, sem play)
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            v = (q.get('jf', [''])[0])[:40]
            if v == '' or re.fullmatch(r'[\w.\-]+', v):
                try:
                    tmp = '/data/client.json.tmp'
                    json.dump({'jf': v, 'node': NODES.get(self.client_address[0]) or '', 'at': int(time.time())}, open(tmp, 'w')); os.replace(tmp, '/data/client.json')
                except Exception as e: print('client', e, flush=True)
            body = b'{}'; ct = 'application/json'
        elif p == '/api/hub/ytpos':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            body = json.dumps(hub.yt_pos(q.get('v', [''])[0], q.get('list', [''])[0])).encode(); ct = 'application/json'
        elif p == '/api/hub/yt':
            body = json.dumps(hub.yt(), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/img':   # pôster/arte/logo da biblioteca (a chave do Jellyfin fica no servidor)
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            try:
                body, ct = jf.image_bytes(q.get('id', [''])[0], q.get('t', [''])[0], q.get('w', ['300'])[0], q.get('h', ['300'])[0])
            except ValueError:
                return self.reply(403, b'', 'text/plain')
            except urllib.error.HTTPError as e:
                return self.reply(404 if e.code == 404 else 502, b'', 'text/plain')
        elif music.on() and (p.startswith('/api/music/') or p.startswith('/groupie/')):   # aba MÚSICA (music.py)
            try: v = music.handle(p, urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else ''), self.client_address[0])
            except Exception as e:
                print('music', p, e, flush=True); return self.reply(502, b'{"ok":false}', 'application/json')
            if v is None: return self.reply(404, b'{}', 'application/json')
            body, ct = v
            if ct == 302:
                self.send_response(302); self.send_header('Location', body); self.send_header('Content-Length', '0'); self.send_header('Cache-Control', 'no-store'); return self.end_headers()
        elif arr.on() and p.startswith('/api/arr/'):   # pedidos pro Radarr/Sonarr dentro da BUSCA (arr.py)
            try: v = arr.handle(p, urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else ''))
            except Exception as e:
                print('arr', p, repr(e)[:300], flush=True); return self.reply(502, b'{"ok":false}', 'application/json')
            if v is None: return self.reply(404, b'{}', 'application/json')
            body = json.dumps(v, ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/static/sendspin.js':
            body = open(APPD + '/sendspin.js', 'rb').read(); ct = 'text/javascript; charset=utf-8'
        elif p == '/api/quip':
            q = urllib.parse.parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            node = q.get('node', [None])[0] or NODES.get(self.client_address[0])
            body = json.dumps(quip(q.get('where', ['ponte'])[0], node, q.get('lang', ['pt'])[0]), ensure_ascii=False).encode(); ct = 'application/json'
        elif p == '/api/lights':
            body = json.dumps(lights_state()).encode(); ct = 'application/json'
        else:
            self.send_response(404); self.end_headers(); return
        self.reply(200, body, ct)

    def reply(self, code, body, ct):
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'public, max-age=86400' if self.path.startswith(('/img', '/groupie/img')) and code == 200 else 'no-store'); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        if self.path.split('?')[0] == '/api/hub/mark':   # marcar visto/não visto (filme, episódio ou série inteira)
            try:
                n = int(self.headers.get('Content-Length') or 0); j = json.loads(self.rfile.read(n) or b'{}')
                ok = jf.mark(j.get('key'), bool(j.get('watched')))
                return self.reply(200 if ok else 500, json.dumps({'ok': ok}).encode(), 'application/json')
            except Exception as e:
                return self.reply(500, json.dumps({'erro': str(e)}).encode(), 'application/json')
        if self.path.split('?')[0] == '/api/music/cmd' and music.on():
            try:
                n = int(self.headers.get('Content-Length') or 0); ok = music.cmd(json.loads(self.rfile.read(n) or b'{}'))
                return self.reply(200 if ok else 400, json.dumps({'ok': ok}).encode(), 'application/json')
            except Exception as e:
                print('music cmd', e, flush=True); return self.reply(502, b'{"ok":false}', 'application/json')
        if arr.on() and self.path.startswith('/api/arr/'):
            # o cabeçalho próprio impede que uma página qualquer aberta na rede faça pedidos (o navegador exigiria CORS)
            if self.headers.get('X-Skippy') != '1': return self.reply(403, b'{}', 'application/json')
            try:
                n = int(self.headers.get('Content-Length') or 0); v = arr.cmd(self.path.split('?')[0], json.loads(self.rfile.read(n) or b'{}'))
                return self.reply(404 if v is None else 200, json.dumps(v or {}).encode(), 'application/json')
            except Exception as e:
                print('arr cmd', repr(e)[:300], flush=True); return self.reply(502, b'{"ok":false}', 'application/json')
        if self.path.split('?')[0] != '/api/light':
            return self.reply(404, b'{}', 'application/json')
        try:
            n = int(self.headers.get('Content-Length') or 0)
            j = json.loads(self.rfile.read(n) or b'{}')
            if j.get('id') not in LMAP or j.get('action') not in ('toggle', 'on', 'off', 'set'):
                return self.reply(403, b'{"erro":"fora da lista branca"}', 'application/json')
            light_action(j['id'], j['action'], j.get('value'))
            time.sleep(0.35)
            state['t'] = 0  # próximo feed redesenha o card de luzes
            self.reply(200, json.dumps(lights_state()).encode(), 'application/json')
        except Exception as e:
            self.reply(500, json.dumps({'erro': str(e)}).encode(), 'application/json')
    def log_message(self, *a): pass

if __name__ == '__main__':
    threading.Thread(target=refresher, daemon=True).start()
    import en; en.start()   # títulos/sinopses/logos em inglês (cache em /data/en.json)
    hub.start()
    ThreadingHTTPServer(("0.0.0.0", 8099), Handler).serve_forever()
