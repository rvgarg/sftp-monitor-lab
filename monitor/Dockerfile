FROM python:3.13-alpine
RUN apk add --no-cache openssh-client
ARG HOST_UID=1000
# match the host user so the bind-mounted key and data folders are usable
RUN adduser -D -u "$HOST_UID" monitor
COPY monitor.py /app/monitor.py
USER monitor
CMD ["python", "/app/monitor.py"]
