"""Pack each test independently so Back never has to unwind another player."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

IDS = {"Preto":"black","Branco":"white","Altas luzes":"highlights","Nitidez":"sharpness","Movimento":"motion",
       "Vermelho":"red","Verde":"green","Azul":"blue","Ciano":"cyan","Magenta":"magenta","Amarelo":"yellow",
       "Filtro RGB":"filter","Escala de cinza":"gray","Gradação":"gradient","Enquadramento":"framing","Uniformidade":"uniformity"}
GROUPS = {"gray":"panel","gradient":"panel","framing":"panel","uniformity":"panel"}

src, dest = map(Path, sys.argv[1:])
index = []
for mode in ("SDR", "HDR10"):
    for prefix, group in [("Ajustar imagem", "basic"), ("Ajustes avançados", "color")]:
        path = src / f"{prefix} {mode}.mp4"
        data = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_chapters","-of","json",path]))
        chapters = data["chapters"]
        for example, test in zip(chapters[::2], chapters[1::2]):
            name = example["tags"]["title"].split(" · ")[1]
            entry = {"mode":mode,"group":GROUPS.get(IDS[name],group),"id":IDS[name]}
            for phase, chapter in [("demo",example),("test",test)]:
                target = f"{len(index)}-{phase}.mp4"
                # Stills need just one frame. Keep the original coded levels and HDR metadata.
                # Motion uses the original seamless cycle, repeated for the full viewing interval.
                motion = name == "Movimento"
                count = (60 if phase == "demo" else 30) if motion else 1
                with TemporaryDirectory() as tmp:
                    unit = Path(tmp)/"unit.mp4"
                    common = ["ffmpeg","-v","error","-y"]
                    subprocess.run(common+["-ss",chapter["start_time"],"-i",path,"-map","0:v:0","-c","copy","-frames:v",str(count),"-map_chapters","-1",unit],check=True)
                    if motion:
                        duration = 60 if phase == "demo" else 300
                        subprocess.run(common+["-stream_loop","-1","-i",unit,"-t",str(duration),"-map","0:v","-c","copy","-movflags","+faststart",dest/target],check=True)
                    else:
                        # Hold the decoded picture throughout playback, with the video surface active.
                        # Two samples with an explicit duration avoid a one-frame end-of-stream.
                        seconds = 300
                        subprocess.run(common+["-stream_loop","1","-i",unit,"-map","0:v","-c","copy","-bsf:v",
                          f"setts=time_base=1/24000:pts=N*{seconds*12000}:dts=N*{seconds*12000}:duration={seconds*12000}",
                          "-video_track_timescale","24000","-movflags","+faststart",dest/target],check=True)
                duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",dest/target]))
                expected = 60 if motion and phase=="demo" else 300
                if abs(duration-expected)>.1:
                    raise ValueError((name,phase,duration,expected))
                entry[phase] = target
            index.append(entry)
(dest/"index.json").write_text(json.dumps(index,ensure_ascii=False))
