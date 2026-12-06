#!/usr/bin/env bash
# Only for the newly provisioned, isolated EC2 lab nodes. No classroom reuse.
set -euo pipefail

role=${1:?infrastructure or compute}
private_ip=${2:?private node IPv4}
server_ip=${3:-}
node_name=${4:-timesheet-$role}
version='v1.36.6+k3s1'
case "$role" in infrastructure|compute) ;; *) echo 'Invalid lab role' >&2; exit 2 ;; esac
# A shared compute role selects worker placement; the Kubernetes node identity
# must be distinct when two agents join the same server.
[[ ${#node_name} -le 63 && "$node_name" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]] || { echo 'Invalid node name' >&2; exit 2; }
[[ $EUID == 0 ]] || { echo 'Run through sudo' >&2; exit 2; }
interface=$(ip -o -4 addr show | awk -v address="$private_ip/" 'index($4,address)==1 {print $2}')
[[ -n "$interface" && "$interface" != *$'\n'* ]] || { echo 'Private interface not uniquely found' >&2; exit 2; }

# The binary and its published checksum are fetched from the same pinned release.
# No unversioned installer or shell fetched over the network is executed.
staging=$(mktemp -d /tmp/timesheet-k3s.XXXXXX)
trap 'rm -rf -- "$staging"' EXIT
release="https://github.com/k3s-io/k3s/releases/download/${version/+/%2B}"
curl --fail --location --retry 3 "$release/k3s" -o "$staging/k3s"
curl --fail --location --retry 3 "$release/sha256sum-amd64.txt" -o "$staging/checksums"
(cd "$staging"; grep -E '[[:space:]]+k3s$' checksums | sha256sum --check -)
if [[ -e /usr/local/bin/k3s ]]; then
  cmp -s /usr/local/bin/k3s "$staging/k3s" || { echo 'Refusing to replace a different K3s binary' >&2; exit 3; }
else
  install -m 0755 "$staging/k3s" /usr/local/bin/k3s
fi

modprobe overlay
modprobe br_netfilter
printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/timesheet-k3s.conf
printf 'net.ipv4.ip_forward=1\nnet.bridge.bridge-nf-call-iptables=1\n' > /etc/sysctl.d/90-timesheet-k3s.conf
sysctl -p /etc/sysctl.d/90-timesheet-k3s.conf
install -d -m 0700 /etc/rancher/k3s
cat > "$staging/config.yaml" <<EOF
node-name: $node_name
node-ip: $private_ip
flannel-iface: $interface
node-label:
  - lab-role=$role
EOF
if [[ "$role" == infrastructure ]]; then
  command=server
  cat >> "$staging/config.yaml" <<EOF
advertise-address: $private_ip
tls-san:
  - $private_ip
  - 127.0.0.1
write-kubeconfig-mode: "0600"
secrets-encryption: true
disable:
  - traefik
  - servicelb
EOF
else
  command=agent
  [[ -n "$server_ip" && -s /etc/rancher/k3s/join-token ]] || { echo 'Protected join token/server address missing' >&2; exit 2; }
  cat >> "$staging/config.yaml" <<EOF
server: https://$server_ip:6443
token-file: /etc/rancher/k3s/join-token
EOF
fi
if [[ -e /etc/rancher/k3s/config.yaml ]]; then
  cmp -s /etc/rancher/k3s/config.yaml "$staging/config.yaml" || { echo 'Refusing to overwrite different node configuration' >&2; exit 3; }
else
  install -m 0600 "$staging/config.yaml" /etc/rancher/k3s/config.yaml
fi
cat > /etc/systemd/system/k3s.service <<EOF
[Unit]
Description=Timesheet lab K3s $command
Wants=network-online.target
After=network-online.target
[Service]
Type=exec
ExecStart=/usr/local/bin/k3s $command --config /etc/rancher/k3s/config.yaml
KillMode=process
Delegate=yes
LimitNOFILE=1048576
LimitNPROC=infinity
TasksMax=infinity
TimeoutStartSec=0
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now k3s
/usr/local/bin/k3s --version
systemctl is-active k3s
systemctl list-timers lab-session-stop.timer --no-pager
