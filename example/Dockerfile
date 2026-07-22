FROM python:3.12-slim

WORKDIR /app

COPY ./libs/ /libs/
RUN pip install --no-cache-dir /libs/

COPY example/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY example/cloud-service cloud-service
COPY example/edge-service edge-service
