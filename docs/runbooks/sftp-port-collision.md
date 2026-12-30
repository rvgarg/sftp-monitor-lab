# Monitor cannot send: `Bad port "tcp://..."`

## Symptom

The monitor pod is `Running`, but no file is delivered. Its log repeats:

    {"event": "attempt_failed", "file": "k8s1.csv", "error": "Bad port \"tcp://10.96.53.139:22\""}

## Impact

Every file fails. Each one is tried 6 times over about 31 seconds, then moved to
`/data/failed`. Nothing is lost, and nothing is resent automatically.

## Diagnosis

1. `kubectl logs deploy/monitor -c monitor`
   The port is a URL instead of `22`, so `sftp` rejects it before connecting. This is not
   a key, permission or network fault.
2. `kubectl get svc sftp`
   The address in the error is the ClusterIP of the `sftp` Service.
3. `kubectl exec deploy/monitor -c monitor -- env | grep ^SFTP_`
   `SFTP_PORT=tcp://10.96.53.139:22` is set, although the manifest never sets it.

## Root cause

Kubernetes adds environment variables for each Service in the namespace to new pods. A
Service named `sftp` creates `SFTP_PORT`, which the monitor reads as its port number.

## Fix

Set `enableServiceLinks: false` in the pod spec (`spec.template.spec`) and apply it.
DNS still resolves `sftp`.

Confirm that no variables remain (this prints `0`):

    kubectl exec deploy/monitor -c monitor -- sh -c 'env | grep -c ^SFTP_'

Then resend each failed file and check the log for `delivered`:

    kubectl exec deploy/monitor -c monitor -- mv /data/failed/k8s1.csv /data/outbound/

## Prevention

- Keep `enableServiceLinks: false` on pods that find Services by DNS.
- Avoid app variable names that start with a Service name.
- Test a real delivery after deploying. A `Running` pod and a `started` log did not show
  this fault.
- Possible improvement, not built: check the port at startup and exit with a clear error.
