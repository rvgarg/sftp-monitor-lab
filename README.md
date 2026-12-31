# SFTP transfer monitor

Delivers files from `data/outbound` to an SFTP server, retries temporary failures and
parks the rest in `data/failed`. A personal lab with synthetic data, not production software.

## Run

    scripts/setup.sh
    docker compose up --build -d
    cp some-file.csv data/outbound/
    docker compose logs -f monitor

To drop large files, copy them as `name.part` and rename when complete.

## Test files

`python3 scripts/make_test_files.py` writes synthetic files to `data/outbound`: a normal,
an empty, a 5 MiB and a badly named one. In the cluster:

    kubectl exec -i deploy/monitor -c monitor -- python - /data/outbound < scripts/make_test_files.py

The empty file is delivered. The bad name is moved to `failed/`.

## Failure cases

| Failure | What happens |
|---|---|
| Server down or unreachable | Retries with a doubling delay, then moves the file to `failed/` |
| Wrong key, host key or permission | Moves to `failed/` at once |
| Upload cut short | Remote file stays `.part`; the whole upload is retried |

To resend, move the file from `data/failed` back to `data/outbound`.

## Published images

CI publishes both images for amd64 and arm64 on every merge to `main`, tagged with the
full commit SHA: `ghcr.io/rvgarg/monitor` and `ghcr.io/rvgarg/sftp-server`.

## Run on Kubernetes

Needs Docker, `kind` and `kubectl`. Both the SFTP server and the monitor run in the cluster.

    scripts/setup.sh
    kind create cluster --name sftp-lab
    docker build -t sftp-server:0.1 server/
    kind load docker-image sftp-server:0.1 --name sftp-lab
    docker build -t sftp-monitor:0.2 monitor/
    kind load docker-image sftp-monitor:0.2 --name sftp-lab
    kubectl create secret generic sftp-keys --from-file=host=keys/host --from-file=client.pub=keys/client.pub
    kubectl create secret generic monitor-keys --from-file=client=keys/client --from-file=known_hosts=keys/known_hosts
    kubectl apply -f k8s/
    kubectl rollout status deploy/sftp
    kubectl rollout status deploy/monitor

`scripts/setup.sh` prints nothing. It creates the keys in `keys/`, the folders in `data/`
and `.env`.

Create both Secrets before applying. If a pod stays in `ContainerCreating` or `Init:0/1`,
create the missing Secret; the pod then starts by itself, which can take a minute or two.

To send a file through the monitor, write it as `.part` and rename it:

    kubectl exec deploy/monitor -c monitor -- sh -c \
      'echo test > /data/outbound/a.csv.part && mv /data/outbound/a.csv.part /data/outbound/a.csv'
    kubectl logs deploy/monitor -c monitor

To resend a failed file:

    kubectl exec deploy/monitor -c monitor -- mv /data/failed/a.csv /data/outbound/

To test the server on its own, forward a port in one terminal:

    kubectl port-forward svc/sftp 2222:22

and upload from another:

    echo "put README.md inbox/test.md" | sftp -b - -i keys/client -P 2222 \
      -o HostKeyAlias=sftp -o UserKnownHostsFile=keys/known_hosts xfer@127.0.0.1
    kubectl exec deploy/sftp -- ls -l /srv/sftp/inbox

The monitor's files are on a PersistentVolumeClaim and survive a replaced pod. A pod
replaced between upload and move sends that file again, so a file can arrive twice.

The server's uploaded files are lost when its container restarts: `inbox` has no volume.

The monitor sets `enableServiceLinks: false`. Otherwise Kubernetes injects
`SFTP_PORT=tcp://...` for the `sftp` Service, which overrides the port number.

The Deployment caps open files before starting `sshd`. kind's default limit is about a
billion, and sessions hung after login.

To remove everything: `kind delete cluster --name sftp-lab`.

## Roll back

Images are tagged with the commit SHA. Run the previous tag to roll back.

## Tests

    python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/pytest           # unit tests
    E2E=1 .venv/bin/pytest     # needs Docker
