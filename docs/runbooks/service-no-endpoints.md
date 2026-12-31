# Files fail with `Connection refused`: Service has no endpoints

## Symptom

Both pods are `Running`, but deliveries fail. The monitor log repeats:

    ssh: connect to host sftp port 22: Connection refused

## Impact

Each file is tried 6 times over about 31 seconds, then moved to `/data/failed`. Nothing
is lost, and nothing is resent automatically.

## Diagnosis

1. `kubectl get pods --show-labels`
   Both pods are `1/1 Running` with no restarts. The server is up and ready, and its label
   is `app=sftp`.
2. `kubectl logs deploy/monitor -c monitor`
   The name `sftp` resolves and the connection is refused, so this is not DNS or a key.
3. `kubectl get endpointslices -l kubernetes.io/service-name=sftp`
   No endpoints: the Service has no pod to send traffic to.
4. `kubectl get svc sftp -o wide`
   The selector is `app=sftp-server`, which matches no pod.

## Root cause

The Service selector did not match the server pod's label, so the Service had no
endpoints. Kubernetes accepts such a Service without any error.

## Fix

    kubectl apply -f k8s/sftp-service.yaml
    kubectl get endpointslices -l kubernetes.io/service-name=sftp

Once an endpoint is listed, resend each failed file and check the log for `delivered`:

    kubectl exec deploy/monitor -c monitor -- mv /data/failed/drill2.csv /data/outbound/

## Prevention

- Change Services through the manifest, not with `kubectl patch` or `edit`.
- After a change, check that the Service has endpoints. `Running` pods do not prove it.
- Alert on `gave_up` in the monitor log (not built yet).
