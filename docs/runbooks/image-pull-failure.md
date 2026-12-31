# Monitor down: `ImagePullBackOff`

## Symptom

The monitor pod is `0/1`, first `ErrImagePull` and later `ImagePullBackOff`. Its events show:

    Failed to pull image "sftp-monitor:9.9": ... pull access denied, repository does not
    exist or may require authorization

## Impact

No files are sent. The monitor uses `Recreate`, so the old pod is removed before the new
one starts. Files stay on the volume, waiting in `/data/outbound`.

## Diagnosis

1. `kubectl get pods -l app=monitor`
   The status is an image pull error, so the container never started. Its logs cannot help.
2. `kubectl describe pod -l app=monitor`
   The events name the image and tag that failed.
3. `docker exec sftp-lab-control-plane crictl images`
   The node has `sftp-monitor` `0.1` and `0.2`, not `9.9`.

## Root cause

The Deployment asked for a tag that was never built or loaded. The node did not have it,
so Kubernetes tried Docker Hub, which refused. "Access denied" here means the image was
not found, not that a password is missing.

## Fix

Restore the manifest and apply it:

    kubectl apply -f k8s/monitor-deployment.yaml
    kubectl rollout status deploy/monitor

Confirm the pod is `1/1 Running` and the log shows `started`.

`kubectl rollout undo deploy/monitor` also returns to the previous version, but then check
that the cluster still matches the manifest in git.

## Prevention

- Change image tags in the manifest, not with `kubectl set image`.
- On kind, load the new tag before applying: `kind load docker-image ...`.
- Run `kubectl rollout status` after a deploy, so a stuck rollout is noticed.
- With `Recreate`, a bad image means downtime. It is still needed here, so that two
  monitors never send the same file.
