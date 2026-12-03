# python:3.12.16-slim
FROM python:3.12.16-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# Debian package versions rotate out of the mirror. The base image digest is the pin.
# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-mysql-client \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 65532 app \
    && useradd --uid 65532 --gid 65532 --create-home --shell /usr/sbin/nologin app \
    && mkdir -p /backups \
    && chown app:app /backups

WORKDIR /opt/gitops-wp

COPY src/automation/pyproject.toml /opt/gitops-wp/pyproject.toml
COPY src/automation/gitops_wp /opt/gitops-wp/gitops_wp

RUN pip install --no-cache-dir .

USER 65532

WORKDIR /backups

ENTRYPOINT ["python", "-m", "gitops_wp"]
