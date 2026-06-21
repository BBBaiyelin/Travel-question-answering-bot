FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python scripts/build_vector_store.py

# 监听端口由环境变量驱动：平台注入 $PORT 时优先生效，否则回退 APP_PORT，默认 8000
EXPOSE 8000
CMD ["python", "-m", "src.main"]

