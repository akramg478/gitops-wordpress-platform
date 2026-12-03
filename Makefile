.PHONY: lint test render

lint:
	ruff check src/automation
	yamllint .
	hadolint images/wordpress/Dockerfile images/tools/Dockerfile
	find . -name '*.sh' -not -path './.git/*' -print0 | xargs -0 shellcheck

test:
	cd src/automation && python -m pytest

render:
	kustomize build deploy/apps/overlays/staging >/dev/null
	kustomize build deploy/apps/overlays/production >/dev/null
	kustomize build deploy/platform/argocd >/dev/null
	kustomize build deploy/platform/monitoring >/dev/null
