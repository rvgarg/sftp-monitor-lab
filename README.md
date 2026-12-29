# SFTP transfer monitor

Delivers files from `data/outbound` to an SFTP server, retries temporary failures and
parks the rest in `data/failed`. A personal lab with synthetic data, not production software.

## Run

    scripts/setup.sh
    docker compose up --build -d
    cp some-file.csv data/outbound/
    docker compose logs -f monitor

To drop large files, copy them as `name.part` and rename when complete.

## Failure cases

| Failure | What happens |
|---|---|
| Server down or unreachable | Retries with a doubling delay, then moves the file to `failed/` |
| Wrong key, host key or permission | Moves to `failed/` at once |
| Upload cut short | Remote file stays `.part`; the whole upload is retried |

To resend, move the file from `data/failed` back to `data/outbound`.

## Run on Kubernetes

Needs Docker, `kind` and `kubectl`. Only the SFTP server runs in the cluster so far; the
monitor still runs with Compose.

    scripts/setup.sh
    kind create cluster --name sftp-lab
    docker build -t sftp-server:0.1 server/
    kind load docker-image sftp-server:0.1 --name sftp-lab
    kubectl create secret generic sftp-keys --from-file=host=keys/host --from-file=client.pub=keys/client.pub
    kubectl apply -f k8s/
    kubectl rollout status deploy/sftp

To test, forward a port in one terminal:

    kubectl port-forward svc/sftp 2222:22

and upload from another:

    echo "put README.md inbox/test.md" | sftp -b - -i keys/client -P 2222 \
      -o HostKeyAlias=sftp -o UserKnownHostsFile=keys/known_hosts xfer@127.0.0.1
    kubectl exec deploy/sftp -- ls -l /srv/sftp/inbox

Uploaded files are lost when the container restarts: `inbox` has no volume yet.

The Deployment caps open files before starting `sshd`. kind's default limit is about a
billion, and sessions hung after login.

To remove everything: `kind delete cluster --name sftp-lab`.

## Roll back

Images are tagged with the commit SHA. Run the previous tag to roll back.

## Tests

    python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/pytest           # unit tests
    E2E=1 .venv/bin/pytest     # needs Docker
