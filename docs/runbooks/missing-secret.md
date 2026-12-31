# Monitor stuck in `Init:0/1`: Secret not found

## Symptom

A new monitor pod stays at `0/1 Init:0/1`. Its events repeat:

    MountVolume.SetUp failed for volume "keys" : secret "monitor-key" not found

## Impact

No files are sent. The monitor uses `Recreate`, so the old pod is removed before the new
one starts. Files stay on the volume.

## Diagnosis

1. `kubectl get pods`
   `Init:0/1` means the first init container has not completed. While the old pod is
   `Terminating` (about 30s), wait: its details describe the previous version.
2. `kubectl logs` shows nothing useful, because no container of the new pod has started.
3. `kubectl describe pod -l app=monitor`
   `FailedMount` names the volume and the Secret it cannot find.
4. `kubectl get secrets`
   `monitor-keys` exists. `monitor-key` does not.

## Root cause

The Deployment referred to a Secret by the wrong name. Volumes are mounted before any
container starts, so the pod could not get past initialisation.

## Fix

    kubectl apply -f k8s/monitor-deployment.yaml
    kubectl rollout status deploy/monitor

Confirm the pod is `1/1 Running` and the log shows `started`.

If the Secret is really missing, create it with the command in the README. The waiting
pod then starts by itself.

## Prevention

- Change the Deployment through the manifest, not with `kubectl patch` or `edit`.
- Create Secrets before applying the manifests, as the README orders them.
- Run `kubectl rollout status` after a deploy, so a stuck pod is noticed.
