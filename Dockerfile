FROM node:22-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/index.html frontend/vite.config.js ./
COPY frontend/src ./src
RUN npm run build

FROM python:3.11-slim
WORKDIR /service
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY backend/app ./app
COPY --from=ui /ui/dist /ui
ENV AGENTTRACE_UI_DIR=/ui DATABASE_URL=sqlite:////data/agenttrace.db PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)"
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
