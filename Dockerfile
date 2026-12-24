FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src HONEYPOT_DATA_DIR=/data \
    HONEYPOT_HOST=0.0.0.0

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# An ordinary user with no privileges. It owns only /data, not the code.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin honeypot \
    && mkdir /data && chown honeypot /data && chmod 700 /data
COPY src ./src

USER honeypot
VOLUME /data
EXPOSE 2222
CMD ["python", "-m", "honeypot"]
