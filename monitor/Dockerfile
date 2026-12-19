FROM python:3.13-alpine
# take Alpine's security fixes, and drop pip: the monitor is standard library only
RUN apk upgrade --no-cache \
 && apk add --no-cache openssh-client \
 && pip uninstall -y pip
ARG HOST_UID=1000
# match the host user so the bind-mounted key and data folders are usable
RUN adduser -D -u "$HOST_UID" monitor
COPY monitor.py /app/monitor.py
USER monitor
CMD ["python", "/app/monitor.py"]
