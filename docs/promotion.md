# Promotion

`staging` is the staging environment. `main` is production.

| Branch | Argo CD app | Path |
| --- | --- | --- |
| `staging` | `wordpress-staging` | `deploy/apps/overlays/staging` |
| `main` | `wordpress-production` | `deploy/apps/overlays/production` |

Ship a change by pushing to `staging`. When that environment is the one you want in production, open a pull request from `staging` into `main` and merge it. The merge is the production deploy.

## What CI does

On every pull request and on every push to `main` or `staging`:

- gitleaks
- hadolint, shellcheck, ruff, yamllint
- pytest
- `kustomize build` of both app overlays, the Argo CD apps, and the monitoring manifests
- kubeconform against Kubernetes 1.31
- Trivy filesystem scan, fail on CRITICAL and HIGH
- dependency review on pull requests

The image job runs only on a push to `main` or `staging`, only after those checks, and only when `src/theme/**`, `src/automation/**`, `images/**`, or `.github/workflows/**` changed. A pin commit touches `deploy/apps/overlays/**` only, so it does not build again.

Image job order:

1. Build the WordPress image and the tools image for `linux` on the runner architecture.
2. Trivy image scan, fail on CRITICAL and HIGH. There is no ignore file. If the base image has an unfixed HIGH, the job fails until someone adds a reviewed exception.
3. SPDX SBOM via `anchore/sbom-action`.
4. Push `sha-<12 char git sha>` and the moving branch tag. CI does not move a sha tag; the tag is the commit that was built.
5. `cosign attest` the SPDX file and `cosign sign` the digest, keyless, GitHub OIDC.
6. Commit the overlay pin on that branch: `newTag` for both images, plus the digest annotations.

The attest and the signature happen after the push because GHCR has to have the digest. The scan happens before the push.

The pin job is the only job with `contents: write`. Image builds on one branch share a concurrency group and do not cancel each other, so two pin commits are not written at the same time. The pin is pushed only if it fast-forwards. If a newer commit is already the branch tip, the push fails and the newer workflow pins its own image.

Production does not reuse the staging digest. The merge to `main` builds a new image and pins `deploy/apps/overlays/production`.
