# Planned one-to-four deployment configuration

This document records the configuration and static Gate 6 review. The overlays
have since been deployed on the fresh three-node EC2 cluster; December 7 live
recovery, network and one-to-four scaling results are in [progress](PROGRESS.md).
Use the [cloud operator guide](CLOUD_DEMO.md) for the current presentation path.
Repeated equal-input resource evaluation remains separate from demo acceptance.

Gate 6 validates source configuration; it does not deploy these overlays. The historical base, static-two and EC2 one-to-two configurations remain available. New overlays under `infra/k8s/overlays/demo-*` prepare the redesigned release:

| Overlay | Worker allocation |
| --- | --- |
| demo-static-one | One fixed worker, no autoscaler |
| demo-static-two | Two fixed workers, no autoscaler |
| demo-static-four | Four fixed workers, no autoscaler |
| demo-autoscale | KEDA/HPA minimum one, maximum four |

All four inherit the same worker image/configuration, .5-core CPU request/limit, 96-MiB memory request, 256-MiB memory limit and sixty-second termination grace. The visible rows-v1 model is fixed at base 1 second/.02 second per row/18-second cap. The new private controller runs on the infrastructure role; consumers stay on the compute role.

## Controller and release prerequisites

The controller uses a persistent local-path PVC, one replica and a Recreate deployment strategy because its durable journal has a single writer. It runs as UID/GID 10001 with a volume group, without a service-account token, host networking, host mounts or cluster RBAC. It receives application fixture credentials and private controller token files; it receives no database or broker connection configuration. Publisher mounts only its publisher token. Existing application JWT permissions remain unchanged.

Additional ingress policies allow controller-to-API HTTP 8000 and publisher/Prometheus-to-controller 9010. API/frontend pods do not gain ingress to the controller, and the controller gains no database/AMQP ingress. Actual CNI policy enforcement and operator port-forward access require live acceptance. The existing metadata-egress policy remains inherited.

The release-packaging gate must create/preserve a separate `demo-control-secrets` Secret with `fixture-json`, `operator-token` and `publisher-token`, after the application identities/history have been prepared. It must package a source-matched backend/frontend image and select the intended overlay. The historical deploy-application.py helper still selects ec2-static-one and creates the historical application Secret; it is not the redesigned release installer. Remote recovery/observation adapters, access tunnelling and watchdog delivery also need release implementation/acceptance. No untested helper path is described as deployed.

## Candidate scaling policy

The source candidate keeps RabbitMQ HTTP QueueLength target five **ready plus unacknowledged** messages per worker. It adds a maximum of four, five-second KEDA polling, at most one additional pod per fifteen seconds, zero scale-up stabilization, sixty-second HPA downscale stabilization and at most one removed pod per fifteen seconds. One consolidated task remains owned by one consumer; queue count approximates demand despite different task durations.

This proposes a visible gradual response. HPA metric/controller timing and pod readiness affect actual transitions. With a minimum of one, the HPA behavior governs the return from several workers to one; KEDA cooldown for scale-to-zero does not supply that delay. The local acceptance harness changes Compose capacity manually and supplies no evidence of this policy's actual timing. Recalibrate and freeze the candidate after real KEDA observations, then repeat fixed/automatic cloud comparisons with identical recorded inputs.

Primary references: [KEDA 2.21 RabbitMQ scaler](https://keda.sh/docs/2.21/scalers/rabbitmq-queue/), [ScaledObject specification](https://keda.sh/docs/2.21/reference/scaledobject-spec/), [Kubernetes HPA behavior](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/).

## Static verification and capacity

`tools/verify_demo_manifests.py` renders base/monitoring and every overlay with `kubectl kustomize`. It validates native objects using Kubernetes **v1.36.6** OpenAPI, and ScaledObject/TriggerAuthentication using generated CRD schemas from the **KEDA 2.21.1** chart. The chart's SHA-256 must match the existing installation pin. Generated CRD specs are parsed without executing Helm metadata templates; IntOrString is normalized for JSON Schema and known object properties are closed for typo detection.

Retain the primary inputs under an ignored schema directory: [Kubernetes OpenAPI](https://raw.githubusercontent.com/kubernetes/kubernetes/v1.36.6/api/openapi-spec/swagger.json) as kubernetes-openapi.json and [KEDA chart](https://kedacore.github.io/charts/keda-2.21.1.tgz) as keda-2.21.1.tgz. Save their URLs/checksums. Run with validation-only dependencies outside the application environment:

```powershell
uv --cache-dir artifacts/uv-cache run --no-project --with PyYAML==6.0.3 --with jsonschema==4.25.1 python tools/verify_demo_manifests.py --schemas artifacts/YOUR_LAB/schemas --output artifacts/YOUR_LAB/static-manifests.json
```

The check also asserts placement, equal worker settings, single-writer controller configuration, token mount scope, fixed/automatic separation, selected allowed/denied ingress paths and nominal workload resource totals. Both primary schema inputs have explicit SHA-256 pins in the validator. Existing verify_ec2_manifests.py remains a compatibility check. Bootstrap Bash/PowerShell/Python syntax and deployment command/credential error handling are checked without executing deployments.

Four worker requests total **2,000 millicores and 384 MiB**; their limits total **two cores and 1 GiB**. A two-vCPU compute node has no spare requested CPU for system/daemon workloads at four such workers. Choose future node capacity with allocatable resources and overhead accounted for during the provisioning review. The report's infrastructure totals include the application, monitoring, controller and migration workload, while KEDA components, node/system services, temporary rollout surge and terminating pods require additional headroom. Nominal sums alone do not prove schedulability.

The source infrastructure workloads request 700m CPU/1,232 MiB and have aggregate limits of six cores/3,424 MiB. The pinned chart defaults add three single-replica KEDA components: each requests 100m CPU/100 MiB and limits one core/1,000 MiB. These are reservations/caps, not measured usage; include them in the later node-size review rather than assuming only application pods occupy the node.

## Live acceptance still required

| Area | Later live evidence |
| --- | --- |
| Deployment | Secret preservation, fixture/image identity, migration ordering, controller PVC permissions/restart retention |
| Placement and capacity | Actual node allocatable resources, four Ready consumers, resource limits, rollout/termination headroom |
| Private paths | Cross-node API/SQL/AMQP/DNS, operator forwarding and observed NetworkPolicy allow/deny |
| KEDA | External metrics, queue interpretation, desired/Ready/activity transitions one through four and back, metric-error behavior |
| Reliability | Independent remote watchdog, process faults, broker recovery, duplicate-safe persistence and graceful scale-in |
| Evidence | Fresh Kubernetes panels, timestamped annotations, repeated equal-input comparisons and verified cleanup |

These remain separate from passing local rehearsals and schema checks. Instructor environment acceptance and the archive/cost review remain recorded project requirements.
