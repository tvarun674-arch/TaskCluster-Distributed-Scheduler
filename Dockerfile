FROM python:3.12-slim
WORKDIR /app
COPY *.py index.html ./
WORKDIR /data
RUN chown 10001:10001 /data
USER 10001:10001
ENV HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/health', timeout=2)"
CMD ["python", "/app/server.py"]
