# The web version of Heat-Seeker, for hosts that run containers (Render, Fly.io, a VPS).
# Set FIRMS_KEY as a secret on the host: Application/.env is not copied in (see .dockerignore).
FROM python:3.12-slim

WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
COPY Application/ .

# Serve on every interface without trying to open a browser; hosts pass their own PORT
ENV FLET_FORCE_WEB_SERVER=1 \
    HOST=0.0.0.0 \
    PORT=8550 \
    PYTHONUNBUFFERED=1
EXPOSE 8550
CMD ["python", "web.py"]
