FROM python:3.14-slim-bookworm@sha256:4d84f2ac464feeb211ba2fdc3e8766446938404b01ab71b16171404119d20b85
WORKDIR /app
COPY python/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY python/app.py ./
ENTRYPOINT ["python", "app.py"]
