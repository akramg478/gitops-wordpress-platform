# gitops-wordpress-platform

WordPress for two namespaces, `staging` and `production`, deployed by Argo CD from this repo. MySQL 8.4 is one replica. Backups are the recovery path. HA MySQL is out of scope.

Images:

- `ghcr.io/akramg478/gitops-wordpress-platform`
- `ghcr.io/akramg478/gitops-wordpress-platform-tools`

The cluster pulls `sha-<12 hex chars>` only. `staging` and `main` tags move and are for humans browsing GHCR. There is no `latest` tag.

`deploy/apps/overlays/*/kustomization.yaml` currently says `newTag: sha-bootstrap`. That tag does not exist. The first successful image build on each branch replaces it. Until then the pods fail image pull.

## Repo map

```text
src/theme/                 plainpress theme, baked into the WordPress image
src/automation/            gitops_wp backup, restore, tags
images/wordpress/          Apache on 8080, www-data, no upstream entrypoint
images/tools/              Python plus the MySQL client
deploy/bootstrap/          one-time root Application
deploy/apps/               WordPress, MySQL, policies, backup CronJob
deploy/platform/argocd/    AppProject and Applications, tracked by the root app
deploy/platform/monitoring/ kube-prometheus-stack values, blackbox, rules, dashboard
```

## Bootstrap

Install Argo CD v3.6.4, then apply the root app. This repo does not vendor Argo CD.

```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.4/manifests/install.yaml
kubectl apply -f deploy/bootstrap/root-app.yaml
```

The root app uses the built-in `default` project and syncs `deploy/platform/argocd` from `main`. That directory holds the `wordpress-platform` project and the child apps. It does not include the root app, so the root app does not manage itself.

Create the namespaces and secrets before the child apps go healthy. Argo can create the namespaces too (`CreateNamespace=true`), but the secrets have to exist or the pods stay in `CreateContainerConfigError`.

In the repository settings, Actions → General → Workflow permissions must allow `GITHUB_TOKEN` to write contents and packages. The workflows declare `packages: write` and, only on the pin job, `contents: write`. If the cluster is outside GitHub's private network, set the GHCR package visibility to public after the first push.

## Secrets

Nothing in git is a live password. `deploy/apps/base/mysql/secret.example.yaml` is not in any kustomization. Do not commit the Secret you create.

```bash
kubectl -n staging create secret generic wordpress-db \
  --from-literal=MYSQL_ROOT_PASSWORD=REPLACE_ME \
  --from-literal=MYSQL_PASSWORD=REPLACE_ME \
  --from-literal=MYSQL_USER=wordpress \
  --from-literal=MYSQL_DATABASE=wordpress \
  --from-literal=MYSQL_EXPORTER_PASSWORD=REPLACE_ME \
  --from-literal=WORDPRESS_AUTH_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_SECURE_AUTH_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_LOGGED_IN_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_NONCE_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_AUTH_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_SECURE_AUTH_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_LOGGED_IN_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_NONCE_SALT=REPLACE_ME

kubectl -n production create secret generic wordpress-db \
  --from-literal=MYSQL_ROOT_PASSWORD=REPLACE_ME \
  --from-literal=MYSQL_PASSWORD=REPLACE_ME \
  --from-literal=MYSQL_USER=wordpress \
  --from-literal=MYSQL_DATABASE=wordpress \
  --from-literal=MYSQL_EXPORTER_PASSWORD=REPLACE_ME \
  --from-literal=WORDPRESS_AUTH_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_SECURE_AUTH_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_LOGGED_IN_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_NONCE_KEY=REPLACE_ME \
  --from-literal=WORDPRESS_AUTH_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_SECURE_AUTH_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_LOGGED_IN_SALT=REPLACE_ME \
  --from-literal=WORDPRESS_NONCE_SALT=REPLACE_ME

kubectl -n monitoring create secret generic grafana-admin \
  --from-literal=admin-user=admin \
  --from-literal=admin-password=REPLACE_ME
```

Replace `REPLACE_ME` locally. Generate the salts with `openssl rand -base64 48` or any other long random string. Do not commit the command output.

Grafana admin credentials come from that Secret. The chart values file does not contain a password. Alertmanager is the chart default: a receiver named `null` and no webhook. Point it at a real receiver with a manifest or Secret that stays outside this repo.

Ingress hosts are `staging.wordpress.example.com` and `wordpress.example.com`, class `nginx`. Change the overlay patches if the DNS names differ. The ingress controller namespace must be named `ingress-nginx`. Kubernetes sets `kubernetes.io/metadata.name` on it, and the WordPress NetworkPolicy allows port 8080 from that namespace.

## Images and promotion

```text
push to staging  ->  checks  ->  build, scan, SBOM, sign  ->  pin deploy/apps/overlays/staging
PR staging into main, merge  ->  same on main  ->  pin deploy/apps/overlays/production
```

`wordpress-staging` tracks branch `staging`, path `deploy/apps/overlays/staging`. `wordpress-production` tracks branch `main`, path `deploy/apps/overlays/production`. The merge is the production deploy. CI builds a new image from `main`. It does not retag the staging image.

A pin commit looks like `deploy(staging): pin wordpress to sha-abc123def456`. It changes only the overlay `newTag` and the pod annotations `gitops-wordpress-platform/image-digest` and `gitops-wordpress-platform/tools-image-digest`. The image workflow ignores commits that do not touch `src/theme/**`, `src/automation/**`, `images/**`, or `.github/workflows/**`.

See [docs/promotion.md](docs/promotion.md) and [docs/rollback.md](docs/rollback.md).

## Verify a signature

Keyless, GitHub Actions OIDC. Use the digest, not the moving tag.

```bash
cosign verify \
  --certificate-identity-regexp '^https://github.com/akramg478/gitops-wordpress-platform/\.github/workflows/ci\.yml@refs/heads/(main|staging)$' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  ghcr.io/akramg478/gitops-wordpress-platform@sha256:DIGEST

cosign verify-attestation \
  --type spdxjson \
  --certificate-identity-regexp '^https://github.com/akramg478/gitops-wordpress-platform/\.github/workflows/ci\.yml@refs/heads/(main|staging)$' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  ghcr.io/akramg478/gitops-wordpress-platform@sha256:DIGEST
```

The same identity applies to `gitops-wordpress-platform-tools`.

## Backup and restore

Staging CronJob `wordpress-backup` runs at 04:00 UTC. Production runs at 03:00 UTC. Each run writes `wordpress-<UTC timestamp>.sql` on the `wordpress-backups` PVC. The job log prints that path.

Restore from a one-off pod. Set the image tag to a `sha-*` tag that exists, and set the dump filename from the job log.

```bash
kubectl -n production apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: wordpress-restore
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 65532
    runAsGroup: 65532
    fsGroup: 65532
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: restore
      image: ghcr.io/akramg478/gitops-wordpress-platform-tools:sha-REPLACE
      args: ["restore", "--input", "/backups/wordpress-YYYYMMDDTHHMMSSZ.sql"]
      env:
        - name: CONFIRM_RESTORE
          value: "yes"
        - name: MYSQL_HOST
          value: mysql
        - name: MYSQL_USER
          valueFrom:
            secretKeyRef: {name: wordpress-db, key: MYSQL_USER}
        - name: MYSQL_PASSWORD
          valueFrom:
            secretKeyRef: {name: wordpress-db, key: MYSQL_PASSWORD}
        - name: MYSQL_DATABASE
          valueFrom:
            secretKeyRef: {name: wordpress-db, key: MYSQL_DATABASE}
      volumeMounts:
        - {name: backups, mountPath: /backups}
        - {name: tmp, mountPath: /tmp}
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
  volumes:
    - name: backups
      persistentVolumeClaim: {claimName: wordpress-backups}
    - name: tmp
      emptyDir: {}
EOF
```

`gitops-wp restore` exits unless `CONFIRM_RESTORE=yes`. List published sha tags with `python -m gitops_wp tags` from `src/automation` (public GHCR, no token).

## Local checks

```bash
make lint
make test
make render
```

`make lint` needs ruff, yamllint, hadolint, and shellcheck. `make render` needs kustomize.

## What the running pods look like

```mermaid
flowchart LR
  git[git branch] --> argo[Argo CD]
  argo --> wp[wordpress Deployment]
  argo --> db[mysql StatefulSet]
  wp --> db
  cron[backup CronJob] --> db
  ghcr[GHCR sha tag] --> wp
  ghcr --> cron
  prom[kube-prometheus-stack] --> wp
  prom --> db
```
