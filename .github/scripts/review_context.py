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
    numbers += re.findall(r"(?<![\w./-])" + re.escape(repo) + r"#(\d+)\b", body, re.I)
    plain = re.sub(r"https?://\S+|[\w.-]+/[\w.-]+#\d+", " ", body)
    return sorted({int(n) for n in numbers + re.findall(r"(?<![\w/])#([1-9]\d*)\b", plain)})


def main():
    repo, number, head = (os.environ[key] for key in ("GITHUB_REPOSITORY", "PR_NUMBER", "HEAD_SHA"))
    pr = json.loads(gh("pr", "view", number, "--repo", repo, "--json",
                       "title,body,headRefOid,baseRefOid,closingIssuesReferences,comments,reviews,statusCheckRollup"))
    if pr["headRefOid"] != head:
        raise SystemExit("PR head changed")
    print(Path("REVIEW.md").read_text(encoding="utf-8"))
    print(json.dumps(pr, ensure_ascii=False))
    linked = {item["number"] for item in pr["closingIssuesReferences"]
              if item["url"].lower().startswith(f"https://github.com/{repo}/issues/".lower())}
    for issue in sorted(linked.union(issue_numbers(pr["body"], repo))):
        try:
            print(gh("issue", "view", str(issue), "--repo", repo, "--json",
                     "number,title,url,body,comments"))
        except subprocess.CalledProcessError:
            print(f"Unavailable issue or approval: {repo}#{issue}")
    prefix = f"repos/{repo}"
    print(gh("api", "--paginate", f"{prefix}/pulls/{number}/comments",
             "--jq", ".[] | {id,in_reply_to_id,path,line,original_line,commit_id,body,html_url}"))
    print(gh("api", "-H", "Accept: application/vnd.github.diff",
             f"{prefix}/compare/{pr['baseRefOid']}...{head}"))


if __name__ == "__main__":
    main()
