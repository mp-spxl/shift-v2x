FROM python:3.12-slim

WORKDIR /app

# Install the local SDK first so it is available when requirements.txt is processed
COPY libs/ /libs/
RUN pip install --no-cache-dir /libs/

COPY services/edge-service/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY services/edge-service/main.py main.py

CMD ["python", "-u", "/app/main.py"]
