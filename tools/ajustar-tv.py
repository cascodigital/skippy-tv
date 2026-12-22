"""Cria os guias 4K. Requer ffmpeg, Pillow e numpy.

Uso: ajustar-tv.py [--sem-texto] [SDR] [HDR10]
--sem-texto deixa só o padrão e os números das barras: o app escreve as
instruções por cima, no idioma do sistema.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 3840, 2160
TEXT = "--sem-texto" not in sys.argv
BASE = Path(__file__).resolve().parent
FONT = subprocess.check_output(["fc-match", "-f", "%{file}", "sans"], text=True)
TITLE, BODY = [ImageFont.truetype(FONT, size) for size in (88, 64)]
RATE = "24000/1001"

def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)

def pq(nits):
    p = (nits / 10000) ** (2610 / 16384)
    return round(64 + 876 * ((3424/4096 + 2413/128*p)/(1+2392/128*p)) ** (2523/32))

def encoder(hdr):
    return ["-c:v","libx265","-preset","ultrafast","-x265-params",
                     "pools=3:frame-threads=2:log-level=error:qp=12:hdr10=1:repeat-headers=1:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(20000000,1):max-cll=2000,400",
                     "-tag:v","hvc1","-colorspace","bt2020nc","-color_primaries","bt2020","-color_trc","smpte2084"] if hdr else [
                     "-c:v","libx264","-preset","ultrafast","-qp","12","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709"]

def guide(hdr, folder):
    mode = "HDR10" if hdr else "SDR"
    names = ["Preto", "Altas luzes" if hdr else "Branco", "Nitidez", "Movimento"]
    files, chapters = [], [";FFMETADATA1"]
    ticks = 0
    for i, name in enumerate(names):
        for demo in [True, False]:
            step = f"{mode} · {name} · " + ("1/2  EXEMPLO EXAGERADO" if demo else "2/2  AJUSTE AGORA")
            if hdr:
                vals = [[0,.005,.02,.05,.1,.5,1], [100,200,400,600,800,1000,2000]][min(i,1)]
                levels = list(map(pq, vals))
                bg = pq([0,100,20,5][i])
                ink = pq(150 if i != 1 else 10)
                dark, light = pq(2), pq(120)
                suffix = " nit"
            else:
                vals = [[12,16,17,18,20,24,28],[225,228,231,233,234,235,240]][min(i,1)]
                levels = vals.copy()
                bg = [16,235,128,64][i]
                ink = 64 if i == 1 else 192
                dark, light = 32,200
                suffix = ""
            intro = ["Observe as barras que saem do preto. No teste real, elas serão bem sutis.",
                     "Observe a diferença entre as barras claras. No teste real, ela muda.",
                     "Veja o halo claro desenhado junto às linhas. Procure esse defeito no teste.",
                     "Observe as barras dando saltos grandes. No teste elas andam mais devagar."]
            actual = ["Menu da TV → Imagem. Preserve o fundo preto e procure as barras mais sutis.",
                      "Observe até onde os detalhes se separam. A TV pode agrupar os picos mais altos." if hdr else
                      "Ajuste o contraste até distinguir 231, 233 e 234 do fundo 235.",
                      "Reduza a nitidez se houver um halo claro nas bordas. Pare quando ele sumir.",
                      "Alterne a suavização. Escolha o movimento que preferir vendo as bordas."]
            image = Image.new("I", (W,H), bg)
            draw = ImageDraw.Draw(image)
            if TEXT:
                draw.text((160,120), step, font=TITLE, fill=ink)
                draw.text((160,300), (intro if demo else actual)[i], font=BODY, fill=ink)
                draw.text((160,1850), "Só observe. Aguarde o teste ou avance um capítulo." if demo else
                          "Use o controle da TV com o vídeo tocando. Volte um capítulo para rever o exemplo.",
                          font=BODY, fill=ink)
            if i < 2:
                if demo:
                    levels = [bg + round((light-bg)*j/6) for j in range(7)] if i == 0 else [dark + round((light-dark)*j/6) for j in range(7)]
                for j, level in enumerate(levels):
                    x = 300 + 480*j
                    draw.rectangle((x,690,x+319,1500), fill=level)
                    if not demo:
                        draw.text((x,1550), f"{vals[j]}{suffix}", font=BODY, fill=ink)
            if i == 2:
                for j,line in enumerate([1,2,4,8,16]):
                    for x in range(300+660*j, 800+660*j, 4*line):
                        if demo:
                            draw.rectangle((x-4,690,x+line+3,1500), fill=light)
                        draw.rectangle((x,690,x+line-1,1500), fill=dark)
            if i == 3:
                for x in range(0,W,240):
                    draw.rectangle((x,690,x+79,1500), fill=light)
            dtype = "<u2" if hdr else "u1"
            raw = folder/"frame"
            raw.write_bytes(np.array(image,dtype=dtype).tobytes() + np.full(W*H//2,512 if hdr else 128,dtype=dtype).tobytes())
            fmt = "yuv420p10le" if hdr else "yuv420p"
            seconds = 12 if demo else 90
            filters = []
            if i == 3:
                # Move only the center band. One tile period wraps seamlessly.
                shift = "48*floor(n/4)" if demo else "8*n"
                filters = ["-filter_complex", f"[0:v]split[top][src];[src]crop=3840:812:0:690,split[l][r];[l][r]hstack,crop=3840:812:x='mod({shift},240)':y=0[b];[top][b]overlay=0:690:format={'yuv420p10' if hdr else 'yuv420'}"]
            codec = encoder(hdr)
            clip = folder/f"{mode}-{i}-{demo}.mp4"
            # Repeat a short closed sequence without re-encoding; keep 23.976 Hz throughout.
            count = (60 if demo else 30) if i==3 else 24
            ff("-stream_loop","-1","-f","rawvideo","-video_size",f"{W}x{H}","-pixel_format",fmt,
               "-framerate",RATE,"-i",raw,*filters,"-frames:v",count,*codec,"-threads","3",
               "-bf","0","-color_range","tv","-video_track_timescale","24000",clip)
            if i < 2 and not demo:
                decoded = subprocess.check_output(["ffmpeg","-v","error","-i",str(clip),"-frames:v","1","-pix_fmt",fmt,"-f","rawvideo","-"])
                y = np.frombuffer(decoded,dtype=dtype)
                assert [y[1000*W+460+480*j] for j in range(7)] == levels
            repeats = max(1,round(seconds*24/count))
            files.extend([f"file '{clip}'"]*repeats)
            end = ticks + repeats*count*1001
            chapters.extend(["[CHAPTER]","TIMEBASE=1/24000",f"START={ticks}",f"END={end}",f"title={step}"])
            ticks = end
    (folder/"files").write_text("\n".join(files)+"\n")
    (folder/"meta").write_text("\n".join(chapters)+"\n")
    ff("-f","concat","-safe","0","-i",folder/"files","-i",folder/"meta","-map","0:v","-map_chapters","1",
       "-c","copy","-movflags","+faststart",BASE/f"Ajustar imagem {mode}.mp4")


# RGB values below are nonlinear signal levels, converted to limited-range Y'CbCr.
HUES = {
    "Vermelho": (1, 0, 0), "Verde": (0, 1, 0), "Azul": (0, 0, 1),
    "Ciano": (0, 1, 1), "Magenta": (1, 0, 1), "Amarelo": (1, 1, 0),
}

def advanced(hdr, folder):
    mode = "HDR10" if hdr else "SDR"
    maximum, span, black = (896, 876, 64) if hdr else (224, 219, 16)
    mid = 512 if hdr else 128
    kr, kb = (.2627, .0593) if hdr else (.2126, .0722)
    dtype, fmt = ("<u2", "yuv420p10le") if hdr else ("u1", "yuv420p")
    peak = (pq(203)-64)/876 if hdr else 1
    sections = [*HUES, "Filtro RGB", "Escala de cinza", "Gradação", "Enquadramento", "Uniformidade"]
    files, chapters = [], [";FFMETADATA1"]
    for index, name in enumerate(sections):
        for demo in (True, False):
            image = Image.new("I", (W,H), black)
            draw = ImageDraw.Draw(image)
            cb = np.full((H//2,W//2), mid, dtype=dtype)
            cr = cb.copy()
            samples = []
            ink = black + round(0.75*span*peak)

            def patch(box, rgb):
                r,g,b = (v*peak for v in rgb)
                luma = kr*r + (1-kr-kb)*g + kb*b
                y = black + round(span*luma)
                u = mid + round(maximum*(b-luma)/(2*(1-kb)))
                v = mid + round(maximum*(r-luma)/(2*(1-kr)))
                x1,y1,x2,y2 = box
                draw.rectangle((x1,y1,x2-1,y2-1),fill=y)
                cb[y1//2:y2//2,x1//2:x2//2] = u
                cr[y1//2:y2//2,x1//2:x2//2] = v
                samples.append(((x1+x2)//2,(y1+y2)//2,(y,u,v)))

            if name in HUES:
                hint = ("Veja como os degraus da mesma cor ficam mais claros." if demo else
                        "Procure degraus que se fundem. Compare o efeito de Cor ou Cores intensas.")
                detail = ("A seguir, as diferenças no extremo claro ficam bem menores." if demo else
                          "Se a faixa melhorar, confira as outras cinco cores. Para acertar matiz e luminância, use medidor.")
                values = [.1,.25,.4,.55,.7,.85,1] if demo else [.70,.80,.88,.92,.96,.98,1]
                for j, val in enumerate(values):
                    x = 240+j*480
                    patch((x,650,x+480,1500), [c*val for c in HUES[name]])
                    draw.text((x+130,1550), f"{round(val*100)}%", font=BODY,fill=ink)
            elif name == "Filtro RGB":
                hint = ("Exemplo do filtro vermelho. Observe quais barras ficam acesas." if demo else
                        "Se houver Modo RGB, selecione vermelho. Branco, amarelo, magenta e vermelho devem acender.")
                detail = ("A próxima tela contém o sinal completo das oito barras." if demo else
                          "Verde: branco, amarelo, ciano e verde. Azul: branco, ciano, magenta e azul. Ao terminar, desligue o filtro.")
                bars = [(1,1,1),HUES["Amarelo"],HUES["Ciano"],HUES["Verde"],HUES["Magenta"],HUES["Vermelho"],HUES["Azul"],(0,0,0)]
                for j,col in enumerate(bars):
                    x = 160+j*440
                    patch((x,680,x+440,1470), [.75*c for c in ((col[0],0,0) if demo else col)])
            elif name == "Escala de cinza":
                hint = "Exemplo com dominante vermelha nos cinzas." if demo else "Compare os tons do escuro ao claro. Alguma faixa parece colorida?"
                detail = "Compare a temperatura de cor por preferência. D65, ganho e corte RGB exigem uma referência medida."
                for j in range(11):
                    x=160+j*320
                    t=j/10
                    patch((x,680,x+320,1500),(t,t*.68,t*.68) if demo else (t,t,t))
            elif name == "Gradação":
                hint = "Exemplo de faixas largas num degradê." if demo else "Procure faixas abruptas na transição. Compare o processamento de imagem ligado e desligado."
                detail = "A rampa usa os níveis digitais disponíveis neste formato."
                ramp=np.linspace(0,1,3520)
                if demo:
                    ramp=np.floor(ramp*8)/8
                row=(black+np.rint(ramp*peak*span)).astype(np.int32)
                image.paste(Image.fromarray(np.tile(row,(720,1))), (160,700))
            elif name == "Enquadramento":
                hint = "Exemplo ampliado: as marcas externas foram cortadas." if demo else "As quatro bordas devem aparecer e o círculo deve ficar redondo."
                detail = "Confira formato de tela e overscan, se disponíveis nesta entrada."
                for gap in ([100,160] if demo else [6,38,100,160]):
                    draw.rectangle((gap,gap,W-gap-1,H-gap-1),outline=ink,width=6)
                draw.ellipse((1250 if demo else 1420,550,2590 if demo else 2420,1550),outline=ink,width=12)
            else:
                hint = "Exemplo com uma mancha artificial no campo cinza." if demo else ""
                detail = "Na próxima tela, observe o campo liso do sofá. Manchas fixas podem ser do painel."
                base=black+round(span*peak*.45)
                draw.rectangle((0,0,W,H),fill=base)
                if demo:
                    draw.ellipse((1450,780,2350,1340),fill=base+round(span*.09))
            title=f"{mode} · {name} · " + ("1/2  EXEMPLO" if demo else "2/2  TESTE")
            if TEXT and (name != "Uniformidade" or demo):
                for pos,line,font in [(205,title,TITLE),(370,hint,BODY),(1710,detail,BODY)]:
                    assert draw.textlength(line,font=font)<W-400, line
                    draw.text((200,pos),line,font=font,fill=ink)
            raw=folder/"advanced.yuv"
            raw.write_bytes(np.asarray(image,dtype=dtype).tobytes()+cb.tobytes()+cr.tobytes())
            clip=folder/f"adv-{mode}-{index}-{int(demo)}.mp4"
            # One second, encoded once. Repeated packets retain the normal HDMI cadence.
            ff("-stream_loop","-1","-f","rawvideo","-pixel_format",fmt,"-video_size",f"{W}x{H}",
               "-framerate",RATE,"-i",raw,"-frames:v",24,*encoder(hdr),"-threads","3","-bf","0",
               "-color_range","tv","-video_track_timescale","24000",clip)
            if samples:
                data=subprocess.check_output(["ffmpeg","-v","error","-i",str(clip),"-frames:v","1","-pix_fmt",fmt,"-f","rawvideo","-"])
                plane=np.frombuffer(data,dtype=dtype).astype(np.int32)
                for x,y,expected in samples:
                    chroma=W*H+y//2*(W//2)+x//2
                    actual=plane[[y*W+x,chroma,chroma+W*H//4]]
                    assert np.max(np.abs(actual-expected))<=1,(title,actual,expected)
            length=12 if demo else 90
            start=len(files)*24024
            files.extend([f"file '{clip}'"]*length)
            chapters.extend(["[CHAPTER]","TIMEBASE=1/24000",f"START={start}",f"END={len(files)*24024}",f"title={title}"])
    (folder/"list").write_text("\n".join(files)+"\n")
    (folder/"chap").write_text("\n".join(chapters)+"\n")
    ff("-f","concat","-safe","0","-i",folder/"list","-i",folder/"chap","-map","0:v","-map_chapters","1",
       "-c","copy","-movflags","+faststart",BASE/f"Ajustes avançados {mode}.mp4")

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for hdr in [m == "HDR10" for m in ("SDR", "HDR10") if m in sys.argv or not {"SDR", "HDR10"} & set(sys.argv)]:
            guide(hdr, Path(tmp))
            advanced(hdr, Path(tmp))
