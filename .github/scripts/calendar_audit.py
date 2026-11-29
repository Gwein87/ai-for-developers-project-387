import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit


METRICS = {
    "largest-contentful-paint": "Largest Contentful Paint",
    "total-blocking-time": "Total Blocking Time",
    "cumulative-layout-shift": "Cumulative Layout Shift",
}
SCORE_THRESHOLD = 0.5


def training_report(url, metric):
    raw_values = {"largest-contentful-paint": (6200, "millisecond", "6.2 s"),
                  "total-blocking-time": (900, "millisecond", "900 ms")}
    value, unit, display = raw_values[metric]
    return {
        "requestedUrl": url,
        "calendarAuditTraining": True,
        "audits": {metric: {"id": metric, "score": 0.2, "numericValue": value,
                            "numericUnit": unit, "displayValue": display}},
    }


def summarize(raw):
    report = {"application": "HexletCalendar", "url": raw["requestedUrl"],
              "training": raw.get("calendarAuditTraining", False)}
    if raw.get("runtimeError"):
        return {**report, "kind": "no-data", "error": raw["runtimeError"]["code"]}

    audits = raw.get("audits", {})
    metrics = [
        {"id": key, "title": title, "score": audits[key]["score"],
         "value": audits[key].get("numericValue"), "unit": audits[key].get("numericUnit"),
         "display_value": audits[key].get("displayValue")}
        for key, title in METRICS.items()
        if isinstance(audits.get(key, {}).get("score"), (int, float))
    ]
    if not metrics:
        return {**report, "kind": "no-data", "error": "NO_PERFORMANCE_METRICS"}

    findings = [metric for metric in metrics if metric["score"] < SCORE_THRESHOLD]
    finding = min(findings, key=lambda metric: (metric["score"], metric["id"]), default=None)
    performance = raw.get("categories", {}).get("performance", {}).get("score")
    return {**report, "kind": finding["id"] if finding else "healthy",
            "performance_score": performance, "threshold": SCORE_THRESHOLD,
            "metrics": metrics, "finding": finding}


def classify(report):
    return report["kind"]


def issue_marker(report):
    kind = classify(report)
    mode = "training" if report["training"] else "live"
    url = urlsplit(report["url"])
    target_url = f"http://localhost{url.path}" if url.hostname == "localhost" else report["url"]
    target = hashlib.sha256(target_url.encode()).hexdigest()[:16]
    key = "journal" if kind in ("healthy", "no-data") else kind
    return f"<!-- calendar-lighthouse:{mode}:{target}:{key} -->"


def gh(*args, repository, body=None):
    return subprocess.run(
        ["gh", *args, "--repo", repository], input=body, text=True,
        encoding="utf-8", capture_output=True, check=True,
    ).stdout.strip()


def find_issue(report, repository):
    marker = issue_marker(report)
    pages = subprocess.run(
        ["gh", "api", "--paginate", "--slurp",
         f"repos/{repository}/issues?state=all&per_page=100"],
        encoding="utf-8", capture_output=True, check=True,
    )
    for page in json.loads(pages.stdout):
        for issue in page:
            lines = (issue["body"] or "").splitlines()
            if "pull_request" not in issue and marker in lines[:1]:
                return {"number": issue["number"], "url": issue["html_url"]}
    return None


def publish(report, repository, run_url, existing, summary, action):
    kind = classify(report)
    journal = kind in ("healthy", "no-data")
    if existing and not journal:
        return {"decision": "duplicate", "url": existing["url"]}

    prefix = "[Учебный аудит]" if report["training"] else "[Аудит]"
    title = f"{prefix} HexletCalendar Lighthouse — {'журнал проверок' if journal else kind}"
    body = f"{issue_marker(report)}\n\n"
    if report["training"]:
        body += f"Учебная находка. Значение метрики смоделировано для проверки автоматизации.\n\n"
    body += (f"{report['url']} · {kind}\n\n{summary}\n\n{action}\n\n"
             f"[Прогон и отчёт calendar-lighthouse-report]({run_url})")

    if existing:
        gh("issue", "edit", str(existing["number"]), "--body-file", "-", repository=repository, body=body)
        return {"decision": "updated", "url": existing["url"]}

    url = gh("issue", "create", "--title", title, "--body-file", "-", repository=repository, body=body)
    return {"decision": "created", "url": url}


def main():
    temp = Path(os.environ["RUNNER_TEMP"])
    source = temp / "calendar-lighthouse-evidence.json"
    command = sys.argv[1]
    if command == "prepare":
        fixture = os.environ["AUDIT_REPORT"]
        directory = temp / "lighthouse"
        directory.mkdir(exist_ok=True)
        if fixture == "live":
            manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            representative = next(entry for entry in manifest if entry["isRepresentativeRun"])
            raw_path = directory / Path(representative["jsonPath"]).name
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
        else:
            raw = training_report("http://localhost/", fixture)
            (directory / "training.report.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
        source.write_text(json.dumps(summarize(raw), indent=2), encoding="utf-8")
        return

    report = json.loads(source.read_text(encoding="utf-8"))
    repository = os.environ["GITHUB_REPOSITORY"]
    existing = find_issue(report, repository)
    if command == "find":
        lookup = {"existing_issue": existing, "kind": classify(report)}
        (temp / "calendar-audit-lookup.json").write_text(json.dumps(lookup), encoding="utf-8")
        print(json.dumps(lookup))
        return

    if not (temp / "calendar-audit-lookup.json").is_file():
        raise RuntimeError("Call the audit lookup tool before publishing")
    params = json.load(sys.stdin)
    run_url = f"{os.environ['GITHUB_SERVER_URL']}/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    result = publish(report, repository, run_url, existing, params["summary"], params["action"])
    (temp / "calendar-audit-result.json").write_text(json.dumps(result), encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
