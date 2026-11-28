"""Collect review evidence from the repository that owns the pull request."""

import json
import os
import re
import subprocess
from pathlib import Path


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True, encoding="utf-8")


def issue_numbers(body, repo):
    # Remove other repositories' links and qualified references before matching #N.
    local = re.compile(r"https://github\.com/" + re.escape(repo) + r"/issues/(\d+)\b", re.I)
    numbers = local.findall(body)
    plain = re.sub(r"https?://\S+|[\w.-]+/[\w.-]+#\d+", " ", body)
    return sorted({int(n) for n in numbers + re.findall(r"(?<![\w/])#([1-9]\d*)\b", plain)})


def main():
    repo, number, head = (os.environ[key] for key in ("GITHUB_REPOSITORY", "PR_NUMBER", "HEAD_SHA"))
    pr = json.loads(gh("pr", "view", number, "--repo", repo, "--json",
                       "title,body,headRefOid,baseRefOid,comments,reviews,statusCheckRollup"))
    if pr["headRefOid"] != head:
        raise SystemExit("PR head changed")
    print(Path("REVIEW.md").read_text(encoding="utf-8"))
    print(json.dumps(pr, ensure_ascii=False))
    for issue in issue_numbers(pr["body"], repo):
        try:
            print(gh("issue", "view", str(issue), "--repo", repo, "--json",
                     "number,title,url,body,comments"))
        except subprocess.CalledProcessError:
            print(f"Unavailable issue or approval: {repo}#{issue}")
    prefix = f"repos/{repo}"
    print(gh("api", "--paginate", f"{prefix}/pulls/{number}/comments",
             "--jq", ".[] | {path,line,body,html_url}"))
    print(gh("api", "-H", "Accept: application/vnd.github.diff",
             f"{prefix}/compare/{pr['baseRefOid']}...{head}"))


if __name__ == "__main__":
    main()
