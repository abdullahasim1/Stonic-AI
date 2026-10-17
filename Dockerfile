FROM python:3.12-slim

WORKDIR /app

# System dependencies (slimmed: imagemagick/chromium were unused; adb kept for phone features)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libasound2-dev \
    portaudio19-dev \
    adb \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY . .


# Create data directory
RUN mkdir -p data logs

EXPOSE 8000

CMD ["python", "server.py"]
