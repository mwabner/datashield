FROM node:22-slim AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home app
COPY datashield ./datashield
COPY --from=web /src/datashield/web ./datashield/web
COPY app.py .
COPY .streamlit ./.streamlit
USER app
EXPOSE 8501 8000
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501","--server.maxUploadSize=20","--browser.gatherUsageStats=false","--server.headless=true"]
