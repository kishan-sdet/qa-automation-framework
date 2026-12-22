FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium
COPY . .
# Default: fast tests that need no browser. Override to run UI tests.
CMD ["pytest", "-m", "api or pipeline"]
