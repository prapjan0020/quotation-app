FROM python:3.12-alpine
WORKDIR /app
COPY . /app
ENV PORT=8080 DATA_DIR=/data
VOLUME /data
EXPOSE 8080
CMD ["python3", "server.py"]
