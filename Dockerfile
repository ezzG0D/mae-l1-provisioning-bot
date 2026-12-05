FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by lxml/ncclient and ping diagnostics
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libxml2-dev \
    libxslt1-dev \
    iputils-ping \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .
COPY src/ ./src/
COPY tests/ ./tests/

EXPOSE 5000

CMD ["python", "bot.py"]
