FROM python:3.12-slim
# deno: o yt-dlp precisa de um runtime JS pros desafios do YouTube (sem ele só sai storyboard; trailer da Central)
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip ca-certificates \
 && curl -fsSL "https://github.com/denoland/deno/releases/latest/download/deno-$(uname -m)-unknown-linux-gnu.zip" -o /tmp/deno.zip \
 && unzip -q /tmp/deno.zip -d /usr/local/bin && rm /tmp/deno.zip \
 && apt-get purge -y curl unzip && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir pillow==11.0.0 tzdata==2025.2 "yt-dlp[default]"
WORKDIR /app
COPY app.py quips.py jf.py en.py arr.py hub.py music.py sendspin.js hub.html dream.html pausa.html casa.html ponte.html tempo.html energia.html i18n.js wallpaper.jpg house.json ./
COPY fonts ./fonts
CMD ["python", "-u", "app.py"]
