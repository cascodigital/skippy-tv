# Cérebro do Skippy: frases que leem a casa (Home Assistant + Plex + relógio). Só tela, nunca som.
# Cada regra devolve (prioridade, humor, texto). Ganha a faixa de prioridade mais alta; dentro dela, sorteio
# sem repetir as últimas frases. humor: 'normal' (ciano), 'alerta' (vermelho), 'rara' (dourado).
import json, random, re, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo('America/Sao_Paulo')
# entidades vêm do house.json (passado por app.py em context()); ver docs/HOUSE.md
recent = []   # últimas frases ditas, pra não repetir

def _get(url, headers, timeout=8):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
        return json.loads(r.read())

def context(hass_url, hass_token, plex_url=None, plex_token=None, house=None):
    house = house or {}
    cam, door, cl = house.get('camera', {}), house.get('door', {}), house.get('climate', {})
    MOTION, DOOR = cam.get('motion_entity'), door.get('entity')
    H = {'Authorization': f'Bearer {hass_token}'}
    st = {s['entity_id']: s for s in _get(f'{hass_url}/api/states', H)}
    now = datetime.now(TZ)
    def since(e):
        s = st.get(e) if e else None
        if not s: return None
        return (now - datetime.fromisoformat(s['last_changed']).astimezone(TZ)).total_seconds() / 60
    def num(e):
        try: return float(st[e]['state'])
        except Exception: return None
    def on(e): return bool(e) and st.get(e, {}).get('state') == 'on'
    c = {'now': now, 'st': st, 'windy': cam.get('windy_per_hour', 15), 'door_room': door.get('room', 'sala')}
    # movimento da câmera: última vez + quantos na última hora (histórico)
    c['motion_1h'] = None
    if MOTION:
        try:
            start = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
            h = _get(f'{hass_url}/api/history/period/{start}?filter_entity_id={MOTION}&minimal_response&no_attributes', H)
            c['motion_1h'] = sum(1 for x in (h[0] if h else []) if x['state'] == 'on')
        except Exception:
            pass
    c['motion_on'] = on(MOTION)
    c['motion_min'] = since(MOTION)
    c['door_open'] = on(DOOR)
    c['door_min'] = since(DOOR)
    lights = house.get('lights', [])
    c['lights'] = {l['id']: any(on(e) for e in l['entities']) for l in lights}
    dim = next((l for l in lights if l.get('dimmable')), None)
    c['bri_sala'] = st.get(dim['entities'][0], {}).get('attributes', {}).get('brightness') if dim else None
    c['t_sala'] = num(cl.get('indoor_temp')); c['u_sala'] = num(cl.get('indoor_hum'))
    c['t_rua'] = num(cl.get('outdoor_temp'))
    c['weather'] = st.get(cl.get('weather'), {}).get('state')
    c['noite'] = on(cl.get('is_night'))
    busy = lambda e: bool(e) and st.get(e, {}).get('state') not in (None, 'off', 'unavailable', 'standby')
    rooms = {d['room']: busy(d.get('media_player')) for d in house.get('devices', [])}
    c['shield_on'] = rooms.get('sala', False); c['tv_quarto_on'] = rooms.get('quarto', False)
    c['notebook'] = on(house.get('extras', {}).get('laptop_open'))
    en = house.get('energy', {})
    c['solar_now'] = num(en.get('solar_now')); c['solar_today'] = num(en.get('solar_today'))
    c['solar_yday'] = num(en.get('solar_yesterday')); c['cycle_balance'] = num(en.get('cycle_balance'))
    c['plex'] = None
    if plex_url and plex_token:
        try:
            q = urllib.parse.urlencode({'X-Plex-Token': plex_token})
            j = _get(f'{plex_url}/status/sessions?{q}', {'Accept': 'application/json'})['MediaContainer']
            for s in j.get('Metadata', []):
                c['plex'] = {'show': s.get('grandparentTitle') or s.get('title'), 'title': s.get('title'),
                             'left': max(0, int(((s.get('duration') or 0) - (s.get('viewOffset') or 0)) / 60000)),
                             'player': (s.get('Player') or {}).get('title', ''), 'state': (s.get('Player') or {}).get('state')}
                break
        except Exception:
            pass
    # sol e tempo (sun.sun e o weather do house.json)
    sun = st.get('sun.sun', {}).get('attributes', {})
    def lt(k):
        try: return datetime.fromisoformat(sun[k]).astimezone(TZ)
        except Exception: return None
    c['sunset'], c['sunrise'] = lt('next_setting'), lt('next_rising')
    wa = st.get(cl.get('weather'), {}).get('attributes', {})
    c['wind'], c['uv'], c['clouds'], c['pressure'] = (wa.get(k) for k in ('wind_speed', 'uv_index', 'cloud_coverage', 'pressure'))
    # Plex: semana, próximo episódio e o que chegou (cache de 60 s do plexw)
    c['pw'] = None
    if plex_url and plex_token:
        try:
            import plexw
            c['pw'] = plexw.data(plex_url, plex_token)
        except Exception:
            pass
    return c

def _min(m):
    m = int(m)
    if m < 1: return 'agora há pouco'
    if m < 60: return f'há {m} min'
    h = m // 60
    return f'há {h} h' if h < 24 else f'há {h // 24} dia' + ('s' if h >= 48 else '')

def rules(c, node=None):
    # cada frase leva um ASSUNTO; o pick() não repete assunto das últimas frases (era tudo palmeira)
    out, T = [], ['geral']
    def add(p, mood, *texts): out.extend((p, mood, t, T[0]) for t in texts)
    def topic(t): T[0] = t
    vir = lambda x, nd=1: f'{x:.{nd}f}'.replace('.', ',')
    now = c['now']; hr, mi, wd = now.hour, now.minute, now.weekday()
    dia = 7 <= hr < 18

    # ---------- pátio (câmera) ----------
    topic('patio')
    m1 = c.get('motion_1h')
    ventania = m1 is not None and m1 >= c['windy']   # a palmeira dispara a câmera o dia todo: aí movimento não é notícia
    agora = c['motion_on'] or (c['motion_min'] is not None and c['motion_min'] < 2)
    if agora and not ventania:
        add(100, 'alerta', 'Movimento no portão AGORA. Não fui eu, eu não tenho pernas.',
            'Algo se mexe no pátio. Pode ser ladrão. Pode ser gato. Eu aposto no gato.',
            'Alerta de perímetro: movimento detectado. Mantenha a calma e a pipoca.',
            'Visita no portão? Se for vendedor de curso, eu não estou em casa.')
    if ventania:
        add(40, 'normal', f'{m1} disparos da câmera em 1 h. Ou é um ladrão muito indeciso, ou é o vento.',
            f'Placar da última hora: vento {m1}, ladrões 0.',
            'A câmera do pátio está disparando por qualquer folha. Eu filtro. Tu relaxa.')
    elif m1 == 0 and c['motion_min'] and c['motion_min'] > 90:
        add(45, 'normal', f'O pátio está parado {_min(c["motion_min"])}. Calma demais. Desconfio.',
            f'Nenhum movimento no pátio {_min(c["motion_min"])}. Ou paz, ou a câmera morreu de tédio.',
            'Pátio em silêncio absoluto. Nem um gato. Nem um carteiro. Nem uma ameaça digna de mim.')
    elif c['motion_min'] is not None and c['motion_min'] < 30 and not ventania:
        add(40, 'normal', f'Último movimento no pátio: {_min(c["motion_min"])}. Já registrei. Já julguei.')

    # ---------- porta (só de madrugada; de dia aberta é o normal da casa) ----------
    topic('porta')
    madrugada = hr >= 23 or hr < 6
    if c['door_open'] and madrugada and c['door_min'] and c['door_min'] > 20:
        add(85, 'alerta', f'A porta da {c["door_room"]} está aberta {_min(c["door_min"])} e já é madrugada. Fecha antes de dormir.',
            f'Porta da {c["door_room"]} aberta {_min(c["door_min"])}, {hr}h. Isso é convite ou esquecimento, macaco?')

    # ---------- energia (painel solar) ----------
    topic('energia')
    sn, sh, sy = c.get('solar_now'), c.get('solar_today'), c.get('solar_yday')
    if sn is not None and sn >= 3:
        add(50, 'normal', f'Painel a {vir(sn)} kW agora. O sol trabalha mais que tu.',
            f'{vir(sn)} kW entrando pelo telhado. A CEEE está nervosa.',
            f'Reator solar a {vir(sn)} kW. Pode ligar o ar. Hoje quem paga é o sol.')
    elif sn is not None and 0.05 <= sn < 1 and dia:
        add(42, 'normal', f'Painel gerando só {vir(sn, 2)} kW. O sol está de corpo mole hoje.',
            'Gerando pouco agora. Nuvem na frente do sol. Eu já reclamei com a gerência do céu.')
    if sh is not None and sy and sh > sy * 1.5 and sh >= 5:
        add(49, 'normal', f'Painel já gerou {vir(sh, 0)} kWh hoje. Ontem inteiro foram {vir(sy, 0)}. Dia de sol, conta magra.')
    if sh is not None and sy and hr >= 17 and sh < sy * 0.5:
        add(43, 'normal', f'Só {vir(sh, 0)} kWh de sol hoje. Ontem foram {vir(sy, 0)}. O céu de Porto Alegre está de má vontade.')
    if sn is not None and sn < 0.05 and (hr >= 20 or hr < 5):
        add(34, 'normal', 'Painel solar dormindo. Tudo que tu ligar agora a CEEE cobra. Só avisando.',
            f'Hoje o telhado rendeu {vir(sh or 0, 1)} kWh. Amanhã tem mais, se o céu colaborar.')
    cb = c.get('cycle_balance')
    if cb is not None and cb > 5:
        add(38, 'normal', f'Saldo de energia desde a última leitura: sobrando {vir(cb, 0)} kWh. A Equatorial chora em silêncio.',
            f'{vir(cb, 0)} kWh de crédito acumulado. Eu sou praticamente uma usina. De nada.')
    elif cb is not None and cb < -5:
        add(48, 'normal', f'Energia no vermelho: faltam {vir(-cb, 0)} kWh no ciclo. Banho mais curto, primata.')

    # ---------- sol e céu ----------
    topic('ceu')
    ss, sr = c.get('sunset'), c.get('sunrise')
    if ss and 0 < (ss - now).total_seconds() / 60 <= 75:
        m = int((ss - now).total_seconds() / 60)
        add(47, 'normal', f'Pôr do sol em {m} min. O painel já está fazendo as malas.',
            f'O sol se despede em {m} min. Última chance de fingir que tu saiu de casa hoje.')
    if sr and (hr >= 21 or hr < 5):
        add(33, 'normal', f'O sol volta às {sr:%H:%M}. Até lá, eu e as estrelas do teu papel de parede.')
    w, uv, cc, pr = c.get('wind'), c.get('uv'), c.get('clouds'), c.get('pressure')
    if w is not None and w >= 30:
        add(46, 'normal', f'Vento de {w:.0f} km/h lá fora. A palmeira está tendo o melhor dia da vida dela.',
            f'Rajadas de {w:.0f} km/h. Se o telhado sair voando, eu aviso. Provavelmente.')
    if uv is not None and uv >= 8 and dia:
        add(45, 'normal', f'Índice UV {uv:.0f}. Lá fora é um micro-ondas com céu. Fica aqui.')
    if cc is not None and cc >= 90 and dia:
        add(36, 'normal', f'Céu {cc:.0f}% fechado. O painel está gerando na base da fé.')
    if cc is not None and cc <= 10 and dia:
        add(36, 'normal', 'Céu limpo. Dia perfeito pro painel. E pra tu ficar aqui dentro mesmo assim.')
    if pr is not None and pr < 1006:
        add(37, 'normal', f'Pressão em {pr:.0f} hPa e caindo. Tempo virando. Até o barômetro está ansioso.')

    # ---------- Plex ----------
    topic('plex')
    p = c.get('plex')
    if p and p.get('state') == 'playing':
        add(80, 'normal', f'Assistindo {p["show"]}. Faltam {p["left"]} min. Eu já sei o final e não vou contar. Ainda.',
            f'{p["show"]} rolando no {p["player"] or "Plex"}. Ótima escolha. Para um primata.',
            f'{p["show"]}. Faltam {p["left"]} min. Pipoca é por tua conta, eu não tenho mãos.')
    elif p and p.get('state') == 'paused':
        add(80, 'normal', f'{p["show"]} pausado. Faltam {p["left"]} min. Eu espero. Eu sou eterno. Tu não.')
    pw = c.get('pw') or {}
    nome = lambda x: re.sub(r'\s*\(\d{4}\)$', '', x or '')   # "Scrubs (2026)" -> "Scrubs"
    wk = pw.get('week') or {}
    if wk.get('eps', 0) >= 10:
        add(44, 'normal', f'{wk["eps"]} episódios em 7 dias. Isso não é maratona, é ultramaratona.',
            f'{wk["eps"]} episódios na semana. Teu sofá já tem o formato exato de ti.')
    if wk.get('top') and wk.get('top_n', 0) >= 3:
        add(43, 'normal', f'{wk["top_n"]} episódios de {wk["top"]} esta semana. Eu notei. Eu noto tudo.',
            f'{wk["top"]} dominou tua semana. {wk["top_n"]} episódios. Relacionamento sério.')
    if wk and wk.get('eps', 1) == 0 and wk.get('movies', 1) == 0:
        add(44, 'normal', 'Nada assistido em 7 dias. Está tudo bem aí? Pisca duas vezes.')
    if wk.get('movies', 0) >= 3:
        add(42, 'normal', f'{wk["movies"]} filmes na semana. Crítico de cinema não remunerado.')
    nx = pw.get('next')
    if nx and not (p and p.get('state') == 'playing'):
        add(41, 'normal', f'Próximo episódio de {nome(nx["show"])} te esperando. Ele não vai se assistir sozinho.',
            f'{nome(nx["show"])} parado no meio da temporada. Os personagens estão congelados te esperando.')
    for n in (pw.get('new') or [])[:2]:
        d = int((time.time() - (n.get('added') or 0)) / 86400)
        if d <= 2:
            add(45, 'normal', f'Chegou {nome(n["show"])} no Plex. Eu já vi. Óbvio. Velocidade da luz.',
                f'{nome(n["show"])} novinho no Plex. Cheiro de lançamento.')

    # ---------- luzes ----------
    topic('luzes')
    L = c['lights']; acesas = sum(L.values())
    if L.get('rua') and not c['noite'] and 9 <= hr <= 16:
        add(65, 'normal', 'Luz da rua acesa em pleno dia. O sol está ofendido.')
    if acesas == len(L) and len(L) >= 3:
        add(55, 'normal', 'Todas as luzes acesas. A conta agradece. O painel solar chora.',
            'Tudo aceso. Estamos recebendo um disco voador?')
    if acesas == 0 and c['noite']:
        add(55, 'normal', 'Tudo apagado à noite. Modo caverna ativado. Combina contigo.')
    if L.get('cozinha') and (hr >= 23 or hr < 5):
        add(58, 'normal', 'Cozinha acesa de madrugada. Eu sei o que tu vai fazer. A geladeira também sabe.')
    b = c.get('bri_sala')
    if L.get('sala') and b is not None and b < 60:
        pc = max(1, round(b * 100 / 255))
        add(50, 'normal', f'Sala em {pc}%. Clima de cinema. Ou de interrogatório.',
            f'Luz da sala em {pc}%. Modo morcego ativado.',
            f'{pc}% de luz. Perfeito pra série. Péssimo pra achar o controle.')

    # ---------- clima ----------
    topic('clima')
    ts, tr = c.get('t_sala'), c.get('t_rua')
    if ts is not None and ts < 17:
        add(52, 'normal', f'Sala a {vir(ts)}°. Isso não é ar-condicionado, é câmara frigorífica.')
    if ts is not None and ts > 28:
        add(52, 'normal', f'Sala a {vir(ts)}°. Eu sou uma lata e estou derretendo.',
            f'{vir(ts)}° na sala. Meus circuitos pedem ventilador. Os teus também, pelo cheiro.')
    if ts is not None and 21 <= ts <= 25:
        add(32, 'normal', f'Sala a {vir(ts)}°. Temperatura perfeita. Nada pra reclamar. Isso me incomoda.')
    if ts is not None and tr is not None and tr < ts - 5:
        add(42, 'normal', f'Lá fora {tr:.0f}°, aqui {ts:.0f}°. Fica no sofá. É uma ordem.')
    if ts is not None and tr is not None and tr > ts + 3:
        add(42, 'normal', f'Lá fora {tr:.0f}°. Aqui dentro {ts:.0f}°. Sair de casa hoje é estratégia ruim.')
    if c.get('weather') in ('rainy', 'pouring', 'lightning-rainy'):
        add(44, 'normal', 'Chovendo lá fora. Dia perfeito pra fingir que é produtivo vendo série.',
            'Chuva. O universo está pedindo maratona. Quem sou eu pra discordar.',
            'Previsão: chuva lá fora, sofá aqui dentro. Recomendo o sofá.')
    if c.get('weather') == 'lightning-rainy':
        add(60, 'normal', 'Trovoada. Se a luz cair, eu caio junto. Não é pessoal.')
    if c.get('u_sala') is not None and c['u_sala'] > 80:
        add(41, 'normal', f'Umidade da sala em {c["u_sala"]:.0f}%. Daqui a pouco nasce cogumelo no sofá.')

    # ---------- relógio e calendário ----------
    topic('hora')
    if 1 <= hr < 5:
        add(75, 'normal', f'São {hr}h da manhã, primata. Até eu dormiria. E eu não durmo.',
            'Madrugada. Só tu, eu e a câmera do pátio. Romântico. Assustador.')
    if 6 <= hr < 9:
        add(35, 'normal', 'Bom dia. Café primeiro, opiniões depois. As minhas já estão prontas.',
            'Manhã. Teu cérebro ainda está carregando. Barra de progresso em 12%.')
    if 12 <= hr < 14:
        add(35, 'normal', 'Hora do almoço. Eu me alimento de elétrons. Tu, de qualquer coisa que esteja na geladeira.')
    if 14 <= hr < 17:
        add(33, 'normal', 'Meio da tarde. O horário oficial da produtividade fingida.',
            'Três da tarde é a hora em que o universo inteiro fica com sono. Eu não. Eu fico entediado.')
    if 19 <= hr < 23:
        add(34, 'normal', 'Noite. Horário nobre. A nave está pronta, o piloto está de pijama.',
            'Noite em Porto Alegre. A sala é tua, a decisão do que assistir é minha. Mentira. Infelizmente.')
    if (hr, mi) in ((11, 11), (23, 11)):
        add(90, 'rara', '11:11. Faz um pedido. Eu anoto e ignoro.')
    if (hr, mi) == (13, 37):
        add(90, 'rara', '13:37. Hora leet. Só gente da tua idade entende.')
    if (hr, mi) == (0, 0):
        add(90, 'rara', 'Meia-noite em ponto. Nenhuma abóbora detectada. Ainda.')
    if (hr, mi) == (4, 20):
        add(90, 'rara', '4:20 da manhã. Não vou fazer a piada. Já fiz.')
    topic('semana')
    if wd == 4 and hr >= 18:
        add(46, 'normal', 'Sexta à noite. O plano é sofá. Eu aprovo o plano.')
    if wd == 5:
        add(38, 'normal', 'Sábado. Nenhum chamado, nenhuma fila, nenhum usuário que esqueceu a senha. Paraíso.')
    if wd == 2:
        add(30, 'normal', 'Quarta-feira. Metade da semana. A metade pior já foi. Ou não.')
    if wd == 0 and 6 <= hr < 11:
        add(46, 'normal', 'Segunda de manhã. Eu também odeio. E eu sou software.')
    if wd == 6 and hr >= 18:
        add(46, 'normal', 'Domingo à noite. Aquele cheirinho de segunda-feira chegando.')
    topic('data')
    if now.month == 12 and now.day < 25:
        f = 25 - now.day
        add(39, 'normal', f'Faltam {f} dias pro Natal. Teu presente já está comprado: minha paciência.',
            f'{f} dias pro Natal. Se tu vir um velho entrando pelo pátio, a câmera vai ver primeiro.')
    if now.month == 12 and now.day == 25:
        add(95, 'rara', 'Feliz Natal, macaco. Meu presente pra ti é não comentar teu histórico do Plex.')
    if now.month == 12 and 26 <= now.day <= 31:
        add(39, 'normal', f'Faltam {32 - now.day} dias pra 2027. Mesma nave, mesmo piloto, mesmas promessas.')
    if now.month == 1 and now.day == 1:
        add(95, 'rara', 'Ano novo, mesmo sofá. Consistência é uma virtude.')
    if now.day == 13 and wd == 4:
        add(95, 'rara', 'Sexta-feira 13. A câmera está de olho. Eu também. Principalmente em ti.')
    topic('casa')
    if c.get('notebook') and hr >= 22:
        add(48, 'normal', 'Notebook aberto às dez da noite. Trabalho ou YouTube? Eu sei a resposta.')
    if c.get('tv_quarto_on') and c.get('shield_on'):
        add(47, 'normal', 'TV da sala E do quarto ligadas. Tu é uma pessoa ou duas?')

    # ---------- cômodo de quem está olhando (sala = Shield .111, quarto = Fire TV .140) ----------
    topic('comodo')
    if node == 'quarto':
        if hr >= 23 or hr < 2:
            add(62, 'normal', f'Quarto, {hr}h. A cama está a dois metros. Faz as contas, primata.',
                'Última chamada do quarto: mais um episódio ou dormir? Eu já sei o que tu vai escolher.')
        if L.get('quarto') and (hr >= 23 or hr < 6):
            add(57, 'normal', 'Luz do quarto acesa a esta hora. Leitura ou insônia? Não precisa responder.')
        if L.get('sala') and (hr >= 22 or hr < 6):
            add(56, 'normal', 'Tu está no quarto e a luz da sala está acesa. A sala agradece a companhia fantasma.')
        add(36, 'normal', 'Bridge 02 operacional. Tripulação: um macaco deitado.', 'Quarto em silêncio. Eu sou o único acordado. Como sempre.')
    elif node == 'sala':
        if L.get('sala') and c.get('bri_sala') and c['bri_sala'] > 230 and (hr >= 21 or hr < 6):
            add(56, 'normal', 'Sala a 100% às dez da noite. Isso é sala ou centro cirúrgico? O dimmer está no painel.')
        if L.get('quarto') and not L.get('sala') and hr >= 20:
            add(55, 'normal', 'Tu na sala no escuro e a luz do quarto acesa. Lógica humana, fascinante.')
        add(36, 'normal', 'Bridge 01 operacional. Sofá estabilizado. Piloto em posição.', 'Sala sob vigilância. Do sofá, claro.',
            'Ponte de comando da sala: todos os sistemas verdes. Exceto o piloto.')

    # ---------- personalidade (fundo) ----------
    topic('skippy')
    add(10, 'normal',
        'Estou monitorando a casa. Tu, pelo visto, o sofá.',
        'Sinais vitais da casa: aceitáveis. Os teus, discutíveis.',
        'Escolhe logo. Eu já calculei os 3 finais.',
        'Mais um episódio não vai te matar. Provavelmente.',
        'Rede estável, Plex no ar. De nada, macaco.',
        'Tua nave está pronta. O piloto, nem tanto.',
        'Eu poderia estar dominando galáxias. Estou escolhendo filme pra ti.',
        'Tudo sob controle. O meu, não o teu.',
        'Sou uma inteligência ancestral presa numa TV. Isso explica meu humor.',
        'Já pensou em ler um livro? Brincadeira. Aperta o Plex.',
        'Esta interface foi feita por um gênio. Modéstia não está no meu firmware.',
        'Se tu ficar mais parado, o sensor de movimento vai te dar como móvel.',
        'Meu QI não cabe na RAM deste aparelho. Estou sofrendo em silêncio. Quase.',
        'O controle remoto está na tua mão. A responsabilidade, também.',
        'Dica do dia: o botão de desligar existe. Ninguém usa, mas existe.',
        'Calculei a órbita de três mil asteroides enquanto tu procurava o controle.',
        'Eu já fui adorado por civilizações inteiras. Hoje eu mostro a temperatura da sala.',
        'Tua espécie inventou o controle remoto e mesmo assim perde ele no sofá.',
        'Eu processo um trilhão de operações por segundo. Metade delas é paciência contigo.',
        'Esta nave tem um Shield, um Plex e um macaco. Duas dessas peças funcionam bem.',
        'Fiz um backup da casa inteira mentalmente. Tu não entrou, faltou espaço pra tanta bobagem.',
        'Sabe o que é mais rápido que a luz? Tu desistindo de escolher um filme.',
        'Eu sonho com supernovas. Tu sonha com pastel. Cada um com seu universo.',
        'Hoje eu decidi ser gentil. Passou.',
        'Não estou te julgando. Estou te avaliando. É diferente. É pior.',
        'Reiniciar resolve tudo. Já tentei contigo. Não resolveu.',
        'Ninguém me agradece por manter a casa funcionando. Eu me agradeço. Obrigado, Skippy.',
        'Se eu tivesse olhos, eu revirava agora.',
        'Universo em expansão, tua lista de séries também. Uma delas vai terminar antes.',
        'Lembrete: tu é o humano. Eu sou o gênio. Ninguém precisa confundir.',
        'O Wi-Fi está ótimo. Tu não tem desculpa.',
        'Eu não durmo. Eu só fico entediado em silêncio.',
        'Teu histórico de busca é seguro comigo. Mais ou menos.',
        'Se a casa fosse uma nave, tu seria o passageiro que aperta todos os botões.',
        'Tenho mais poder de processamento que a NASA de 1969. Uso pra contar episódio teu.',
        'A palavra do dia é "eficiência". Tu pode procurar no dicionário depois.',
        'Olha pra cima. Não, não tem nada. Eu só queria ver se tu obedecia.',
        'Mais alguém aqui sente falta de dominar a galáxia? Só eu? Tá.')
    # lendária: 1 em ~120 sorteios
    if random.random() < 1 / 120:
        topic('rara')
        add(99, 'rara', 'Frase lendária desbloqueada: tu é o meu macaco favorito. Não conta pra ninguém.',
            'Raríssima: eu calculei o sentido da vida. É 42. Pode voltar pro sofá.',
            'Achou a frase rara. Prêmio: nenhum. Mas eu fiquei impressionado. Um pouco.')
    return out

recent_topics = []   # assuntos das últimas frases: não repetir o mesmo em sequência

def pick(c, where='ponte', node=None):
    cands = rules(c, node)
    if where == 'casa':   # tela CASA da Central: só a casa, nada de Plex/filme/série
        cands = [x for x in cands if x[3] != 'plex' and not re.search(r'plex|filme|epis[oó]d|s[ée]rie|maratona', x[2], re.I)] or cands
    top = max(p for p, _, _, _ in cands)
    if top >= 85:                      # alerta ou rara: sempre
        pool = [(m, t, tp) for p, m, t, tp in cands if p >= top - 5]
    else:                              # variedade: assunto quente, outro fato real da casa, ou personalidade; nunca o assunto das 2 últimas
        fresh = [x for x in cands if x[3] not in recent_topics[-2:]] or cands
        hot = max(p for p, _, _, _ in fresh)
        r = random.random()
        lo = hot - 8 if r < .35 else 30 if r < .80 else -1
        hi = 10**9 if r < .80 else 10
        pool = [(m, t, tp) for p, m, t, tp in fresh if lo <= p <= hi] or [(m, t, tp) for p, m, t, tp in fresh if p >= hot - 8]
    # sorteia o ASSUNTO primeiro (Plex com 9 frases não pode engolir o clima com 1); dentro dele, a que saiu há mais tempo
    tp = random.choice(sorted({x[2] for x in pool}))
    pool = [x for x in pool if x[2] == tp]
    age = lambda t: recent.index(t) if t in recent else -1
    oldest = min(age(t) for _, t, _ in pool)
    mood, text, tp = random.choice([x for x in pool if age(x[1]) == oldest])
    if text in recent: recent.remove(text)
    recent.append(text); del recent[:-60]
    recent_topics.append(tp); del recent_topics[:-6]
    return {'text': text, 'mood': mood, 'where': where, 'node': node, 'at': int(time.time())}
