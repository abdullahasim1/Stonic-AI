FROM python:3.12-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libasound2-dev \
    portaudio19-dev \
    imagemagick \
    adb \
    chromium \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY . .

# Node.js for WhatsApp
RUN apt-get update && apt-get install -y nodejs npm && \
    PUPPETEER_SKIP_DOWNLOAD=true npm install && \
    apt-get remove -y nodejs npm && apt-get autoremove -y

# Create data directory
RUN mkdir -p data logs

EXPOSE 8000

CMD ["python", "server.py"]
