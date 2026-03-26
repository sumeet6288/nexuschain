FROM python:3.9-slim
WORKDIR /app

# Install system dependencies first (if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Use PORT environment variable (Cloud Run requirement)
ENV PORT 8080
EXPOSE $PORT

# Use Gunicorn with proper timeout settings
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 main:app
