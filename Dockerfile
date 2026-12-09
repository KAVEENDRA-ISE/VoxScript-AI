FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/index.html ./
COPY frontend/src src
COPY frontend/public public
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m -u 1000 studio
WORKDIR /home/studio/app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && chown studio:studio .
COPY --from=web /web/dist frontend/dist
COPY backend backend
USER studio
ENV HOME=/home/studio MODEL=small VOX_DEVICE=cpu
EXPOSE 7860
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","7860","--ws-max-size","65536"]
