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

## Roll back

Images are tagged with the commit SHA. Run the previous tag to roll back.

## Tests

    python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/pytest           # unit tests
    E2E=1 .venv/bin/pytest     # needs Docker

## Who wrote what

Retry logic and CI pipeline: Raghav Garg. Server image, Compose file, upload code and
tests: generated with Claude Code and reviewed by Raghav Garg.
