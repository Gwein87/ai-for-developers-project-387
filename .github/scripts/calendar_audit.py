import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def collect(url, training_status):
    report = {"application": "HexletCalendar", "url": url, "training": training_status is not None}
    if training_status is not None:
        return {**report, "status": training_status, "healthy_body": False}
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


def issue_marker(report):
    kind = classify(report)
    mode = "training" if report["training"] else "live"
    target = hashlib.sha256(report["url"].encode()).hexdigest()[:16]
    key = "journal" if kind in ("healthy", "no-data") else kind
    return f"<!-- calendar-audit:{mode}:{target}:{key} -->"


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
    title = f"{prefix} HexletCalendar /api/health — {'журнал проверок' if journal else kind}"
    body = f"{issue_marker(report)}\n\n"
    if report["training"]:
        body += f"Учебная находка. Ответ {report['status']} смоделирован для проверки автоматизации.\n\n"
    body += (f"{report['url']} · {kind}\n\n{summary}\n\n{action}\n\n"
             f"[Прогон и отчёт calendar-health-report]({run_url})")

    if existing:
        gh("issue", "edit", str(existing["number"]), "--body-file", "-", repository=repository, body=body)
        return {"decision": "updated", "url": existing["url"]}

    url = gh("issue", "create", "--title", title, "--body-file", "-", repository=repository, body=body)
    return {"decision": "created", "url": url}


def main():
    temp = Path(os.environ["RUNNER_TEMP"])
    source = temp / "calendar-health-report.json"
    command = sys.argv[1]
    if command == "collect":
        url = os.environ["APP_URL"].rstrip("/") + "/api/health"
        training = os.environ["TRAINING_STATUS"]
        report = collect(url, None if training == "live" else int(training))
        source.write_text(json.dumps(report, indent=2), encoding="utf-8")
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
