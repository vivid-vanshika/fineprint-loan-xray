# 1) build the website
FROM node:22-slim AS web
WORKDIR /srv/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web ./
RUN npm run build

# 2) run the API, which also serves the built website
FROM python:3.12-slim
WORKDIR /srv
COPY backend/requirements-run.txt backend/requirements-run.txt
RUN pip install --no-cache-dir -r backend/requirements-run.txt
COPY backend backend
COPY samples samples
COPY --from=web /srv/web/dist web/dist
WORKDIR /srv/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
