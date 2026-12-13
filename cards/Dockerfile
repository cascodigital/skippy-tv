FROM python:3.12-slim
RUN pip install --no-cache-dir pillow==11.0.0 tzdata==2025.2 yt-dlp
WORKDIR /app
COPY app.py quips.py plexw.py hub.py hub.html dream.html casa.html ponte.html tempo.html energia.html wallpaper.jpg house.json ./
COPY fonts ./fonts
CMD ["python", "-u", "app.py"]
