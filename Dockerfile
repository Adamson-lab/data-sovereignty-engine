FROM python:3.12-slim
WORKDIR /srv
COPY sovereign/ sovereign/
COPY examples/ examples/
USER 10001
EXPOSE 8082
CMD ["python","-m","sovereign","serve","--port","8082"]
