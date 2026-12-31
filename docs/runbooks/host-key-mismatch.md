# Files fail at once: host key verification failed

## Symptom

Pods are healthy, but a file moves to `/data/failed` after one attempt. The log shows:

    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!
    Offending ED25519 key in /keys/known_hosts:1
    Host key verification failed.

## Impact

Every file fails at once with `PermanentError`. There is no retry. Nothing is lost.

## Diagnosis

1. `kubectl get pods` and `kubectl get endpointslices -l kubernetes.io/service-name=sftp`
   Healthy pods and one endpoint: not a startup or Service fault.
2. `kubectl logs deploy/monitor -c monitor`
   The connection reached a server, and its key did not match the trusted one.
3. `kubectl exec deploy/monitor -c monitor -- cat /keys/known_hosts`
   The key the monitor trusts.
4. `kubectl exec deploy/sftp -- ssh-keygen -y -f /keys/host`
   The key the server presents.
5. `cat keys/host.pub`
   The server's key is unchanged, so the trusted entry is the wrong one.

## Root cause

The `monitor-keys` Secret held another host key in `known_hosts`.

## Fix

With a real partner, first confirm the new key through a separate channel, such as a phone
call. A changed key can mean a rebuild or an attack.

The Secret is not in git, so applying `k8s/` does not repair it:

    kubectl create secret generic monitor-keys --from-file=client=keys/client \
      --from-file=known_hosts=keys/known_hosts --dry-run=client -o yaml | kubectl apply -f -
    kubectl rollout restart deploy/monitor

Then resend each failed file and check for `delivered`:

    kubectl exec deploy/monitor -c monitor -- mv /data/failed/drill4.csv /data/outbound/

## Prevention

- Never turn off host key checking to get files moving.
- Agree with partners that they announce a key change in advance.
- Alert on `PermanentError` (not built yet).
