"""Check report reference identities and save a source/claim register."""

import hashlib
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/report-20261210/sources"


def check(reference):
    request = urllib.request.Request(
        reference["url"], headers={"User-Agent": "Timesheet-report-source-audit/1.0"}
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        data = response.read()
        status = response.status
        final_url = response.url
    text = data.decode("utf-8", errors="replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    result = {
        **reference,
        "checked_at": datetime.now(UTC).isoformat(),
        "status": status,
        "resolved_url": final_url,
        "page_title": re.sub(r"\s+", " ", title.group(1)).strip() if title else None,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }
    assert status == 200 and len(data) > 1000
    (OUT / f"reference-{reference['id']:02}.html").write_bytes(data)
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manuscript = json.loads((ROOT / "docs/report/manuscript.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, manuscript["references"]))
    body = " ".join(
        block.get("text", "") + " " + block.get("caption", "") for block in manuscript["blocks"]
    )
    citations = [int(number) for number in re.findall(r"\[(\d+)\]", body)]
    assert set(citations) == {r["id"] for r in results}
    first_use = list(dict.fromkeys(citations))
    assert first_use == sorted(first_use), first_use
    (OUT / "source-register.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "references": len(results),
                "all_http_200": True,
                "bidirectional_citation_coverage": True,
                "first_use_order": first_use,
            }
        )
    )


if __name__ == "__main__":
    main()
