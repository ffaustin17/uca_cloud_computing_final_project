# K3s host configuration

This directory records configuration of the VM running Kubernetes itself. Application Deployments/Services/PVCs live in ../k8s/; these are separate layers.

## Verified server checkpoint

`server.yaml` mirrors the network settings manually applied to `/etc/rancher/k3s/config.yaml` on the existing `cloud-vm` server, K3s v1.37.2+k3s1. After restarting k3s, the user verified the node is Ready with InternalIP 192.168.56.10 and active system pods are healthy. The first immediate node read still showed the previous NAT IP; a later read confirmed the update. No CLI override was changed to achieve it.

- VirtualBox Adapter 1 / guest enp0s3: NAT 10.0.2.15/24; default route via 10.0.2.2 for downloads.
- Adapter 2 / enp0s8: host-only 192.168.56.10/24, persistent NetworkManager profile Wired connection 1, no gateway/DNS, never-default enabled.
- Host-only Windows interface: 192.168.56.1/24. SSH on .10:22 works; user logs in as ffaustin.
- Existing client credentials are `/etc/rancher/k3s/k3s.yaml`; they are NOT the server config and must not be committed or pasted into chat.

`node-ip` determines the registered node address; `advertise-address` selects the API server address advertised to cluster members. `flannel-iface` selects the private VM underlay for VXLAN traffic. `tls-san` includes the address used by administrative clients in the serving certificate. Cross-node traffic is not validated until a compute node joins.

## Applying on a matching machine

Inspect existing flags/configuration first; do not overwrite another machine's settings. Adapt addresses/interface names. Install the reviewed contents as `/etc/rancher/k3s/config.yaml`, then restart k3s and verify nodes/pods. CLI flags can override file settings. Do not rerun the installer or delete Kubernetes objects merely to change these network values.

The existing cluster has no PVCs and its listed services are Kubernetes API, DNS, metrics-server and Traefik. The offline snapshot Before Final Cloud Project preserves the preceding classroom state. No project application resources are deployed yet at this checkpoint.

## Remaining steps

Infrastructure VM allocation is 2 vCPUs/4096 MiB RAM. After reboot, the user verified nproc and Kubernetes node capacity both report 2 CPUs; the node remains Ready at .10 with healthy active system pods and 1.7 GiB guest memory available. VirtualBox reported Aborted after the preceding shutdown; its cause remains unestablished despite the successful boot. Transfer code/images, deploy the initial application, and add the separate compute VM before final 1-versus-2-worker/elasticity trials. KEDA 2.21 is tested on Kubernetes 1.34-1.36, so the existing 1.37 cluster requires explicit compatibility validation; keep the installed K3s intact until a deliberate alternative is selected.

References: https://docs.k3s.io/installation/configuration ; https://docs.k3s.io/cli/server ; https://docs.k3s.io/cli/agent .
