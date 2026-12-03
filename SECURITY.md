# Security

Report a vulnerability through GitHub private vulnerability reporting:

https://github.com/akramg478/gitops-wordpress-platform/security/advisories/new

Do not open a public issue for a secret, a credential, or an unfixed image CVE.

## Secrets

Passwords, WordPress salts, and the Grafana admin password are Kubernetes Secrets created with `kubectl`. They are not committed. `deploy/apps/base/mysql/secret.example.yaml` is an example and is not part of any kustomization. CI rejects rendered manifests that contain `password:` or `MYSQL_ROOT_PASSWORD:`.

The backup and MySQL init scripts read credentials from the environment and pass them to the client through a mode `0600` defaults file. They do not print the values.

## Images

Workflows pin third-party GitHub Actions to a full commit SHA. Base images are pinned by digest in the Dockerfiles and in the MySQL and exporter manifests. The tag comment next to a digest is the tag that digest was resolved from.

CI builds only after secret scan, Dockerfile lint, shellcheck, ruff, pytest, kustomize, kubeconform, yamllint, and a Trivy filesystem scan. The image is scanned with Trivy before it is pushed. CRITICAL and HIGH fail the job. An SPDX SBOM is attached with `cosign attest`, and the image is signed keyless with GitHub OIDC. Verify commands are in the README.

The WordPress process is uid 33, port 8080, read-only root, all capabilities dropped. The theme is in the image. Uploads are the only WordPress path on a PVC.

## Cluster policy

NetworkPolicy objects limit WordPress, MySQL, the backup job, and blackbox. They assume the ingress controller namespace is `ingress-nginx` and that DNS pods are in `kube-system`. kubelet probes are host traffic and are not selected by these policies on typical Calico and Cilium defaults.
