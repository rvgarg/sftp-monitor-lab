# Monitor stuck in `Pending`: claim cannot be bound

## Symptom

The new monitor pod stays `Pending`. Its events show:

    0/1 nodes are available: pod has unbound immediate PersistentVolumeClaims

## Impact

No files are sent. The monitor uses `Recreate`, so the old pod is already gone. Files on
the original volume are safe.

## Diagnosis

1. `kubectl get pods`
   `Pending`: the pod was never scheduled, so there are no containers or logs.
2. `kubectl describe pod -l app=monitor`
   Scheduling failed because of a claim.
3. `kubectl get pvc`
   `monitor-data-2` is `Pending` and asks for class `fast`. `monitor-data` is `Bound`.
4. `kubectl get events --field-selector involvedObject.name=monitor-data-2`
   `storageclass.storage.k8s.io "fast" not found`
5. `kubectl get storageclass`
   Only `standard` exists.

## Root cause

The Deployment used a new claim that named a storage class the cluster does not have, so
no volume could be created for it.

A claim that is `Pending` only because no pod uses it yet is normal with
`WaitForFirstConsumer`. The `ProvisioningFailed` event is what marks this one as a fault.

## Fix

    kubectl apply -f k8s/monitor-deployment.yaml
    kubectl rollout status deploy/monitor

`apply` does not remove the extra claim. After checking that no pod uses it:

    kubectl delete pvc monitor-data-2

Never delete `monitor-data`: its reclaim policy is `Delete`, so the files go with it.

## Prevention

- Check `kubectl get storageclass` before naming a class.
- Change claims through the manifests.
- Run `kubectl rollout status` after a deploy.
