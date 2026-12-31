FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src
COPY requirements.txt .
COPY deployment/requirements.txt deployment/requirements.txt
RUN pip install --no-cache-dir -r deployment/requirements.txt
COPY src/ src/
COPY deployment/ deployment/
RUN useradd --create-home demo
USER demo
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn deployment.app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
