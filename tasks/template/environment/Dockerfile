FROM python:3.12.12-slim-bookworm
WORKDIR /app
RUN mkdir /app/output && chown 10001:10001 /app/output
COPY data/ /app/data/
USER 10001:10001
