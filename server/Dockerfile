FROM alpine:3.22
# test server only: it exists so the monitor has something real to talk to
# take Alpine's security fixes
RUN apk upgrade --no-cache \
 && apk add --no-cache openssh-server \
 && adduser -D -s /sbin/nologin xfer \
 && sed -i 's/^xfer:!/xfer:*/' /etc/shadow \
 && mkdir -p /srv/sftp/inbox && chown xfer /srv/sftp/inbox
COPY sshd_config /etc/ssh/sshd_config
CMD ["/usr/sbin/sshd", "-D", "-e"]
