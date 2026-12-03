# Architecture

## Trust boundaries

GitHub is the source of truth for manifests and for image tags. Argo CD syncs from git. It does not build images.

GHCR holds the images. A `sha-*` tag is written once and is the only tag the cluster runs. The branch tags `staging` and `main` move. The pod annotation `gitops-wordpress-platform/image-digest` records the registry digest of the WordPress image that CI pushed with that tag. The tools image digest is `gitops-wordpress-platform/tools-image-digest` on the backup pod template.

The WordPress container does not use the upstream entrypoint. `wp-config.php` calls `getenv()` for the database settings and the salts. The values are not in the image. Apache listens on 8080 as www-data. The root filesystem is read-only. Writable paths are emptyDirs on `/tmp`, `/var/run/apache2`, and `/var/lock/apache2`, plus the uploads PVC at `wp-content/uploads`. The plainpress theme is copied into the image at build time.

`/var/www/html` is a VOLUME in the official WordPress image, so a child build cannot put files there. DocumentRoot is `/usr/src/wordpress`, which is the copy the official image already ships.

## MySQL

One replica, one PVC, official `mysql:8.4.13`. HA is out of scope. Restore a dump if the volume is lost.

The 8.4 entrypoint re-execs itself with `gosu` as the mysql user when the process starts as root. This StatefulSet sets `runAsUser: 999` and `fsGroup: 999`, so that path is skipped and mysqld does not start as root. The data volume has to be writable by uid 999, which `fsGroup` provides on a normal CSI volume.

The first-boot helper server uses `--skip-networking` and a socket. `exporter-user.sh` runs from `/docker-entrypoint-initdb.d` on an empty data directory and talks to that socket. It creates `exporter` from `MYSQL_EXPORTER_PASSWORD`. The script is not executed again on later starts. If the volume already exists and the user is missing, run the same script once from a shell in the MySQL pod.

mysqld-exporter is a sidecar on 127.0.0.1:3306, port 9104, user `exporter`, password from `MYSQLD_EXPORTER_PASSWORD`. The grants are `PROCESS`, `REPLICATION CLIENT`, and `SELECT`.

The MySQL container drops all capabilities, sets `allowPrivilegeEscalation: false`, and uses a read-only root. `/var/lib/mysql`, `/var/run/mysqld`, and `/tmp` are the writable mounts.

## Network

WordPress accepts TCP 8080 from the namespace named `ingress-nginx` and from the namespace named `monitoring`. Monitoring is the blackbox probe, not a WordPress metrics port. Egress is MySQL TCP 3306 and DNS in `kube-system` on UDP/TCP 53.

MySQL accepts 3306 from pods labeled `app.kubernetes.io/name: wordpress` or `wordpress-backup`, and 9104 from the `monitoring` namespace. Backup pods have the same MySQL and DNS egress and no ingress.

Blackbox may open 8080 to WordPress pods in `staging` and `production`, and DNS. Prometheus in `monitoring` may scrape it on 9115.

kubelet liveness and readiness probes come from the node. These policies do not select that traffic. That matches the usual Calico and Cilium default. A CNI that applies NetworkPolicy to host probes will break the probes until the policy allows the node.

## Monitoring

`kube-prometheus-stack` chart 94.4.1 is an Argo CD Helm app. Values stay short: Grafana persistence on, Grafana admin from Secret `grafana-admin`, Prometheus retention 15d, default rules left on, and the Helm release label selector turned off so ServiceMonitors and Probes in `staging`, `production`, and `monitoring` are scraped.

Blackbox is a small Deployment, not a second chart. The Probe sets `jobName: wordpress` and uses the image's `http_2xx` module. Alerts use `probe_success`, `kube_deployment_status_replicas_unavailable`, `up{job="mysql"}`, `kubelet_volume_stats_*`, and `argocd_app_info`. The Argo CD ServiceMonitor selects the `argocd-metrics` Service from the v3.6.4 install (port name `metrics`, 8082).

Alertmanager is untouched. The chart's default route ends at a receiver named `null`.

## Sizes

| | database | uploads | backups |
| --- | --- | --- | --- |
| staging | 5Gi | 5Gi | 5Gi |
| production | 20Gi | 20Gi | 20Gi |

No StorageClass is set. The cluster default is used. WordPress staging runs 1 replica. Production runs 2, with a PodDisruptionBudget `minAvailable: 1`.
