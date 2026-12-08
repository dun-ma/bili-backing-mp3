FROM node:22-alpine AS encoder
WORKDIR /ui
COPY hosted/package*.json ./
RUN npm ci --ignore-scripts

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt 'gunicorn>=23,<28'
COPY cloud_app.py bili_mp3.py ./
COPY hosted/index.html hosted/app.js hosted/encode.js hosted/
COPY --from=encoder /ui/node_modules/lamejs /app/hosted/node_modules/lamejs
USER 65534:65534
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --timeout 120 cloud_app:application"]
