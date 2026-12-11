"""Draw original monochrome report figures from the audited measurement series."""

import argparse
import json
import math
import subprocess
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/report-20261210/figures"
RUNTIME = Path(
    r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt\dependencies"
)
W = 468
pdfmetrics.registerFont(TTFont("Main", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("MainBold", r"C:\Windows\Fonts\timesbd.ttf"))


def text(c, x, y, value, size=10.5, bold=False, anchor="middle"):
    c.setFillColorRGB(0, 0, 0)
    c.setFont("MainBold" if bold else "Main", size)
    method = {"middle": c.drawCentredString, "start": c.drawString, "end": c.drawRightString}[
        anchor
    ]
    for index, line in enumerate(value.split("\n")):
        method(x, y - index * (size + 1.5), line)


def box(c, x, y, width, height, label, shade=0.96, size=10.5):
    c.setFillGray(shade)
    c.setStrokeGray(0)
    c.setLineWidth(0.65)
    c.rect(x, y, width, height, fill=1)
    lines = label.count("\n") + 1
    text(c, x + width / 2, y + height / 2 + (lines - 1) * (size + 1.5) / 2 - 3, label, size)


def arrow(c, x1, y1, x2, y2, dashed=False):
    c.setStrokeGray(0)
    c.setFillGray(0)
    c.setLineWidth(0.8)
    c.setDash(3, 2) if dashed else c.setDash()
    c.line(x1, y1, x2, y2)
    c.setDash()
    theta = math.atan2(y2 - y1, x2 - x1)
    p = c.beginPath()
    p.moveTo(x2, y2)
    for angle in (theta + 2.65, theta - 2.65):
        p.lineTo(x2 + 5 * math.cos(angle), y2 + 5 * math.sin(angle))
    p.close()
    c.drawPath(p, fill=1, stroke=0)


def save(name, height, draw, output=OUT):
    path = output / (name + ".pdf")
    c = canvas.Canvas(str(path), pagesize=(W, height))
    c.setTitle(name.replace("_", " "))
    c.setAuthor("Fabrice Faustin")
    # Keep strokes at diagram edges inside the rasterized page boundary.
    c.translate(1, 1)
    c.scale((W - 2) / W, (height - 2) / height)
    draw(c)
    c.save()
    poppler = next((RUNTIME / "native/poppler").rglob("pdftoppm.exe"))
    subprocess.run(
        [str(poppler), "-r", "300", "-png", "-singlefile", str(path), str(path.with_suffix(""))],
        check=True,
        capture_output=True,
    )


def architecture(c):
    text(c, 0, 139, "Synchronous", 10.5, True, "start")
    box(c, 100, 119, 70, 28, "Client")
    box(c, 212, 119, 134, 28, "API + generation")
    box(c, 388, 119, 78, 28, "Artifact")
    arrow(c, 170, 133, 212, 133)
    arrow(c, 346, 133, 388, 133)
    text(c, 0, 89, "Asynchronous", 10.5, True, "start")
    box(c, 100, 74, 60, 28, "API")
    box(c, 212, 91, 104, 23, "Database")
    box(c, 212, 60, 104, 23, "Queue")
    box(c, 388, 60, 78, 28, "Worker")
    arrow(c, 160, 91, 212, 102)
    arrow(c, 160, 83, 212, 72)
    arrow(c, 316, 72, 388, 72)
    text(c, 337, 100, "Independent writes", 9.5, False, "start")
    text(c, 0, 30, "Durable pipeline", 10.5, True, "start")
    nodes = [
        (100, 48, "API"),
        (157, 113, "Request + snapshot\n+ outbox"),
        (280, 60, "Publisher"),
        (350, 50, "Queue"),
        (410, 56, "Worker"),
    ]
    for x, width, label in nodes:
        box(c, x, 8, width, 34, label, size=9.5)
    for left, right in zip(nodes, nodes[1:]):
        arrow(c, left[0] + left[1], 25, right[0], 25)


def deployment(c):
    text(c, 0, 181, "Operator browser", 11, True, "start")
    arrow(c, 104, 179, 173, 179)
    text(c, 187, 181, "Loopback forwards / application entry", 10.5, False, "start")
    c.setStrokeGray(0)
    c.setLineWidth(0.6)
    c.rect(0, 22, W, 140)
    text(c, W / 2, 149, "One Availability Zone: private cloud network", 10.5, True)
    for x, width, title in [
        (7, 204, "Infrastructure / K3s server"),
        (219, 117, "Compute agent 1"),
        (344, 117, "Compute agent 2"),
    ]:
        c.rect(x, 36, width, 103)
        text(c, x + width / 2, 125, title, 10.2, True)
    for y, label in [
        (103, "Frontend / API"),
        (81, "PostgreSQL / outbox / results"),
        (59, "RabbitMQ / publisher"),
        (37, "Controller / monitoring / journal"),
    ]:
        box(c, 15, y, 188, 18, label, size=9.5)
    for x in (227, 352):
        box(c, x, 84, 101, 22, "Worker pod", size=10.5)
        box(c, x, 49, 101, 22, "Worker pod", size=10.5)
    arrow(c, 173, 173, 108, 139)
    text(
        c,
        W / 2,
        7,
        "Workers use broker deliveries and database connections across cluster Services",
        10,
    )
    c.line(211, 80, 219, 80)
    c.line(336, 80, 344, 80)


def control_loop(c):
    nodes = [
        (0, 60, "Queue\ndemand"),
        (71, 59, "KEDA\nmetric"),
        (141, 63, "HPA\ndesired"),
        (215, 68, "Deployment"),
        (294, 91, "Scheduler /\nkubelet"),
        (396, 72, "Ready\nworkers"),
    ]
    for x, width, label in nodes:
        box(c, x, 34, width, 32, label)
    for left, right in zip(nodes, nodes[1:]):
        arrow(c, left[0] + left[1], 50, right[0], 50)
    c.setLineWidth(0.8)
    c.line(432, 34, 432, 13)
    c.line(432, 13, 30, 13)
    arrow(c, 30, 13, 30, 34)
    text(c, 234, 1, "Processing drains demand; the next observation closes the feedback loop", 9.5)


def recovery(c):
    labels = [
        "Result\ncommitted",
        "Injected\nprocess exit",
        "Redelivered\nreceipt",
        "Redelivery\nacknowledged",
    ]
    times = ["0.000 s", "+0.077 s", "+1.978 s", "+2.180 s"]
    for index, (label, at) in enumerate(zip(labels, times)):
        x = index * 121
        box(c, x, 28, 105, 35, label, size=10.5)
        text(c, x + 52.5, 12, at, 10)
        if index < 3:
            arrow(c, x + 105, 45, x + 121, 45)


def plot_line(c, values, bounds, region, dash=False, gray=0, step=False):
    x0, y0, width, height = region
    xmin, xmax, ymin, ymax = bounds
    c.setStrokeGray(gray)
    c.setLineWidth(1.1)
    c.setDash(4, 2) if dash else c.setDash()
    path = c.beginPath()
    last = None
    for x, y in values:
        if not xmin <= x <= xmax:
            continue
        xx = x0 + (x - xmin) / (xmax - xmin) * width
        yy = y0 + (y - ymin) / (ymax - ymin) * height
        if last is None:
            path.moveTo(xx, yy)
        else:
            if step:
                path.lineTo(xx, last)
            path.lineTo(xx, yy)
        last = yy
    c.drawPath(path)
    c.setDash()


def elasticity(c, evidence):
    series = next(s for s in evidence["scaling"] if "134118" in s["path"])
    start = series["samples"][0]["at"]
    burst = min(s["at"] - start for s in series["samples"] if s["label"] == "burst")
    normal = min(s["at"] - start for s in series["samples"] if s["label"] == "normal-return")
    regions = [(35, 126, 420, 66), (35, 28, 420, 66)]
    for index, (x, y, w, h) in enumerate(regions):
        c.setFillGray(0.92)
        c.rect(x + burst / 225 * w, y, (normal - burst) / 225 * w, h, fill=1, stroke=0)
        c.setStrokeGray(0.75)
        c.setLineWidth(0.3)
        ticks = [0, 20, 40, 60] if index == 0 else [0, 1, 2, 3, 4]
        maximum = 60 if index == 0 else 4
        for tick in ticks:
            yy = y + tick / maximum * h
            c.line(x, yy, x + w, yy)
            text(c, x - 7, yy - 3, str(tick), 9.5, anchor="end")
        for tick in [0, 30, 60, 90, 120, 150, 180, 210]:
            xx = x + tick / 225 * w
            c.line(xx, y, xx, y - 3)
            if index == 1:
                text(c, xx, y - 14, str(tick), 9.5)
        c.setStrokeGray(0)
        c.line(x, y, x + w, y)
        c.line(x, y, x, y + h)
    text(c, 35, 204, "Queue messages", 10.5, True, "start")
    text(c, 35, 106, "Desired and Ready workers", 10.5, True, "start")
    queries = [q for q in evidence["metrics"]["queries"] if q["panel"] == "RabbitMQ work queue"]
    for q in queries:
        unacked = "unacked" in q["query"]
        data = [
            (at - start, float(value)) for at, value in q["response"]["data"]["result"][0]["values"]
        ]
        plot_line(
            c,
            data,
            (0, 225, 0, 60),
            regions[0],
            dash=unacked,
            gray=0.38 if unacked else 0,
            step=True,
        )
    for field, dash in [("desired", True), ("ready", False)]:
        data = [(s["at"] - start, s[field]) for s in series["samples"]]
        plot_line(
            c, data, (0, 225, 0, 4), regions[1], dash=dash, gray=0.4 if dash else 0, step=True
        )
    text(c, 455, 204, "Solid: ready messages; dashed: unacknowledged", 9.5, anchor="end")
    text(c, 455, 106, "Solid: Ready; dashed: desired", 9.5, anchor="end")
    text(c, 245, 1, "Seconds since first sample", 10)


def earlier(c, evidence):
    names = [("fixed-one", "Fixed one"), ("fixed-two", "Fixed two"), ("automatic", "Automatic 1-2")]
    x0, y0, w, h = 90, 27, 350, 62
    for tick in (0, 30, 60, 90):
        x = x0 + tick / 100 * w
        c.setStrokeGray(0.75)
        c.setLineWidth(0.3)
        c.line(x, y0, x, y0 + h)
        text(c, x, y0 - 13, str(tick), 9.5)
    for index, (mode, label) in enumerate(names):
        row = evidence["earlier"][mode]
        y = y0 + h - index * 22 - 17
        c.setFillGray([0.28, 0.65, 0.85][index])
        c.setStrokeGray(0)
        c.rect(x0, y, row["mean_seconds"] / 100 * w, 13, fill=1)
        low = x0 + row["min_seconds"] / 100 * w
        high = x0 + row["max_seconds"] / 100 * w
        c.line(low, y + 6.5, high, y + 6.5)
        c.line(low, y + 3, low, y + 10)
        c.line(high, y + 3, high, y + 10)
        text(c, x0 - 7, y + 3, label, 10, anchor="end")
        text(
            c,
            x0 + row["mean_seconds"] / 100 * w + 7,
            y + 3,
            f"{row['mean_seconds']:.2f}",
            10,
            anchor="start",
        )
    text(c, 255, 1, "Mean completion time (seconds)", 10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument(
        "--evidence", type=Path, default=ROOT / "artifacts/report-20261210/audited-evidence.json"
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    save("architecture", 153, architecture, args.output_dir)
    save("deployment", 193, deployment, args.output_dir)
    save("control_loop", 75, control_loop, args.output_dir)
    save("worker_recovery", 73, recovery, args.output_dir)
    save("elasticity", 217, lambda c: elasticity(c, evidence), args.output_dir)
    save("earlier_comparison", 99, lambda c: earlier(c, evidence), args.output_dir)
    print(json.dumps({"figures": 6, "directory": str(args.output_dir)}))


if __name__ == "__main__":
    main()
