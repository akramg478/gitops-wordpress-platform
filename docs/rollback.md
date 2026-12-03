# Rollback

Git is the source of truth. The running tag is the `newTag` in the overlay for that environment. Confirm it before and after any rollback:

```bash
kubectl -n production get deploy wordpress \
  -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}{.spec.template.metadata.annotations.gitops-wordpress-platform/image-digest}{"\n"}'
```

Use `-n staging` and `wordpress-staging` for staging. The annotation is on the pod template, so a running pod shows the same digest:

```bash
kubectl -n production get pods -l app.kubernetes.io/name=wordpress \
  -o jsonpath='{.items[0].metadata.annotations.gitops-wordpress-platform/image-digest}{"\n"}'
```

List tags that still exist:

```bash
PYTHONPATH=src/automation python -m gitops_wp tags
gh api --paginate "/user/packages/container/gitops-wordpress-platform/versions" --jq '.[] | .metadata.container.tags[]'
```

The Python command uses the public GHCR token endpoint and prints only `sha-*` tags. `gh` uses your GitHub login.

`revisionHistoryLimit` is 5 on the WordPress Deployment and the MySQL StatefulSet, so `kubectl rollout undo` can see a few old ReplicaSets. That history lives on the cluster. The next Argo CD sync puts the git tag back. Do not treat `kubectl rollout undo deploy/wordpress -n production` as the fix.

## 1. Argo CD history

Automated sync is on, with `selfHeal: true`. A rollback to an old revision is reverted to the branch HEAD on the next reconcile unless auto-sync is off.

```bash
argocd app set wordpress-production --sync-policy none
argocd app history wordpress-production
argocd app rollback wordpress-production ID
```

Check the image command above. The old revision still names a `sha-*` tag. When you want git to own the deploy again, revert or pin that tag in git and turn auto-sync back on:

```bash
argocd app set wordpress-production --sync-policy automated --auto-prune --self-heal
```

## 2. Git revert

This is the path that stays, because Argo CD syncs the branch.

```bash
git checkout main
git log --oneline -- deploy/apps/overlays/production
git revert PIN_COMMIT_SHA
git push origin main
```

For staging, revert on `staging` and push `staging`. Argo CD applies the previous `newTag`. The image for that tag is still in GHCR. CI does not rebuild, because the revert only changes `deploy/**`.

## 3. Override the kustomize image

The same self-heal constraint applies. The root app syncs the Application objects from git, so an edit in the UI is reverted unless the root app is paused.

```bash
argocd app set wordpress-platform --sync-policy none
argocd app set wordpress-production \
  --kustomize-image ghcr.io/akramg478/gitops-wordpress-platform:sha-OLDER
argocd app sync wordpress-production
```

In the UI that is the application's kustomize image override, then Sync. Pick a `sha-*` tag from the list above. When the incident is over, put the tag in git and restore automated sync on `wordpress-platform`:

```bash
argocd app set wordpress-platform --sync-policy automated --auto-prune --self-heal
```

Repeat the app names with `wordpress-staging` for staging. The tools image is a second kustomize image (`gitops-wordpress-platform-tools`). Set it the same way if the backup job has to move with WordPress.
