import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def collect(url, training):
    report = {"application": "HexletCalendar", "url": url, "training": training}
    if training:
        return {**report, "status": 503, "healthy_body": False}
    try:
        with urlopen(url, timeout=90) as response:
            return {**report, "status": response.status,
                    "healthy_body": response.read(8) == b"Healthy"}
    except HTTPError as error:
        return {**report, "status": error.code, "healthy_body": False}
    except (URLError, OSError) as error:
        return {**report, "status": None, "error": str(error)}


def classify(report):
    status = report["status"]
    if status is None:
        return "no-data"
    if status != 200:
        return f"http-{status}"
    return "healthy" if report["healthy_body"] else "unexpected-body"


def publish(report, verdict, issues, run):
    kind = classify(report)
    finding = kind not in ("healthy", "no-data")
    mode = "training" if report["training"] else "live"
    target = hashlib.sha256(report["url"].encode()).hexdigest()[:16]
    key = kind if finding else "journal"
    marker = f"<!-- calendar-audit:{mode}:{target}:{key} -->"
    existing = next((i["number"] for i in issues if marker in i["body"]), None)
    scope = f"<!-- calendar-audit:{mode}:{target}:"
    candidate = next((i for i in issues if i["number"] == verdict["duplicate"]), None)
    if (finding and existing is None and candidate
            and scope in candidate["body"]
            and f"{scope}journal -->" not in candidate["body"]):
        existing = verdict["duplicate"]
    prefix = "[Учебный аудит]" if report["training"] else "[Аудит]"
    title = f"{prefix} HexletCalendar /api/health — {kind if finding else 'журнал проверок'}"
    body = f"{marker}\n\n"
    if report["training"]:
        body += "Учебная находка. Ответ 503 смоделирован для проверки автоматизации.\n\n"
    body += (f"{report['url']} · {kind}\n\n{verdict['summary']}\n\n"
             f"{verdict['action']}\n\n[Прогон и отчёт calendar-health-report]({run})")
    if existing and finding:
        result = f"Совпадение с #{existing}. Повторная публикация пропущена."
    else:
        command = ["edit", str(existing)] if existing else ["create", "--title", title]
        result = subprocess.run(["gh", "issue", *command, "--body-file", "-"],
                                input=body, text=True, capture_output=True, check=True).stdout.strip()
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(f"{body}\n\n{result}\n")
    print(result)


if __name__ == "__main__":
    temp = Path(os.environ["RUNNER_TEMP"])
    source = temp / "calendar-health-report.json"
    if sys.argv[1] == "collect":
        url = os.environ["APP_URL"].rstrip("/") + "/api/health"
        source.write_text(json.dumps(collect(url, os.environ["TRAINING"] == "true"), indent=2))
    else:
        run = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        publish(json.loads(source.read_text()), json.loads((temp / "verdict.json").read_text()),
                json.loads((temp / "issues.json").read_text()), run)
