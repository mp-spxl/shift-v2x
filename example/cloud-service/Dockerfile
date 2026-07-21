FROM python:3.12-slim

WORKDIR /app

COPY libs/ /libs/
RUN pip install --no-cache-dir /libs/

COPY services/cloud-service/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY services/cloud-service/main.py main.py

CMD ["python", "-u", "/app/main.py"]
