FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home app
COPY datashield ./datashield
COPY app.py .
COPY .streamlit ./.streamlit
USER app
EXPOSE 8501
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501","--server.maxUploadSize=20","--browser.gatherUsageStats=false","--server.headless=true"]
