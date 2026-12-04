"""Offline schema/image/policy and migration-stage checks for an actual release bundle."""

import argparse
import json
from pathlib import Path

from deploy_release import validate_bundle
from deploy_release_kubernetes import prepare
from verify_demo_manifests import demo_invariants, validators


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--schemas", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest = validate_bundle(args.bundle)
    checks = validators(args.schemas)
    references = {image["reference"] for image in manifest["images"].values()}
    report = {"passed": False, "release": manifest["release"], "variants": {}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise ValueError("Use a new validation output")
    for file in sorted((args.bundle / "kubernetes").glob("*.json")):
        documents = json.loads(file.read_text())["items"]
        for doc in documents:
            errors = list(checks[doc["apiVersion"], doc["kind"]].iter_errors(doc))
            if errors:
                raise ValueError(f"{file.name}/{doc['metadata']['name']}: {errors[0].message}")
            pod = doc.get("spec", {}).get("template", {}).get("spec", {})
            for container in pod.get("containers", []):
                assert container["image"] in references and container["imagePullPolicy"] == "Never"
        variant = demo_invariants(documents, file.stem.removeprefix("demo-"))
        plan_folder = args.output.parent / (args.output.stem + "-" + file.stem)
        plan = prepare(args.bundle, plan_folder, file.stem)
        commands = plan["core_install_or_quiesced_update"]
        migration_wait = next(
            i for i, call in enumerate(commands) if "--for=condition=complete" in call
        )
        app_apply = next(i for i, call in enumerate(commands) if "application.json" in call)
        assert migration_wait < app_apply
        phase_documents = []
        for phase in ("foundation", "stateful", "migration", "application", "demo"):
            phase_documents += json.loads((plan_folder / f"{phase}.json").read_text())["items"]
        for doc in phase_documents:
            checks[doc["apiVersion"], doc["kind"]].validate(doc)
        variant.pop("worker")
        report["variants"][file.stem] = {
            "resources": len(documents),
            "staged_resources": len(phase_documents),
            "migration_gated": True,
            **variant,
        }
    assert len(report["variants"]) == 4
    report["passed"] = True
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": True, "release": manifest["release"], "variants": 4}))


if __name__ == "__main__":
    main()
