FROM python:3.13-alpine
WORKDIR /app
COPY app.py index.html ./
RUN mkdir /data && chown nobody /data
USER nobody
ENV DATA_DIR=/data
EXPOSE 8080
CMD ["python","app.py"]
