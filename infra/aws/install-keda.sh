#!/usr/bin/env bash
# Operator-only installation on the infrastructure node; no application JWTs.
set -euo pipefail
values=${1:?path to reviewed keda-values.yaml}
helm_version='v3.22.1'
chart_version='2.21.1'
chart_sha='76b45621e48e18c9872cdc0c46295e4cbac1236fd379d06bca38ef91d8fb883e'
[[ $EUID == 0 ]] || { echo 'Run through sudo' >&2; exit 2; }
staging=$(mktemp -d /tmp/timesheet-keda.XXXXXX)
trap 'rm -rf -- "$staging"' EXIT
archive="helm-$helm_version-linux-amd64.tar.gz"
curl --fail --location --retry 3 "https://get.helm.sh/$archive" -o "$staging/$archive"
curl --fail --location --retry 3 "https://get.helm.sh/$archive.sha256sum" -o "$staging/checksum"
(cd "$staging"; sha256sum --check checksum)
tar -xzf "$staging/$archive" -C "$staging"
install -D -m 0755 "$staging/linux-amd64/helm" "/opt/timesheet-tools/helm-$helm_version"
curl --fail --location --retry 3 "https://kedacore.github.io/charts/keda-$chart_version.tgz" -o "$staging/keda.tgz"
printf '%s  %s\n' "$chart_sha" "$staging/keda.tgz" | sha256sum --check -
"/opt/timesheet-tools/helm-$helm_version" upgrade --install keda "$staging/keda.tgz" \
  --kubeconfig /etc/rancher/k3s/k3s.yaml \
  --namespace keda --create-namespace --values "$values" \
  --wait --timeout 5m --history-max 3
/usr/local/bin/k3s kubectl -n keda get deployments,pods -o wide
