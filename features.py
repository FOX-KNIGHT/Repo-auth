"""Deep scan, issue handling and private reports. `a` is the running agent module."""
import base64, json, os, re, tempfile
from pathlib import Path

import brain

PLAN, DONE = "<!--agent:plan-->", "<!--agent:done-->"
SCAN = ('Assess this repository honestly. health is 0-100. Never quote secret values.\n'
        'JSON: {"health": 0, "suggestions": [""], "security": [""], '
        '"architecture": "short Markdown: what it does, main parts, how they connect"}\n')


def open_reports(a):
    """Clone the private reports repo with its own narrow token. Refuses a public one."""
    token = os.getenv("REPORTS_TOKEN")
    if not token:
        return None
    full = f"{a.ME['login']}/agent-reports"
    if not a.http("GET", f"https://api.github.com/repos/{full}", headers={"Authorization": f"Bearer {token}"})["private"]:
        raise SystemExit("agent-reports must be private")
    auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = {**a.PUSH_ENV, "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {auth}"}
    folder = Path(tempfile.mkdtemp())
    a.git(folder, "clone", "-q", f"https://github.com/{full}.git", ".", env=env)
    return folder, env


def save_reports(a, reports):
    folder, env = reports
    a.git(folder, "add", "-A")
    if a.git(folder, "status", "--porcelain"):
        a.git(folder, "-c", "user.name=repo-agent", "-c", "user.email=agent@users.noreply.github.com",
              "commit", "-qm", "scan results")
        a.git(folder, "push", "-q", "origin", "HEAD", env=env)


def leaks(a, folder):
    """Pattern search over every tracked file, run locally. Reports the place, never the value."""
    found = []
    for name in a.git(folder, "ls-files").splitlines():
        path = folder / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 500_000:
            continue
        text = path.read_text(errors="ignore")
        found += [f"Possible key in `{name}`, line {text.count(chr(10), 0, m.start()) + 1}" for m in a.SECRET.finditer(text)]
        if re.fullmatch(r"\.env(\.local|\.prod\w*)?", path.name):
            found.append(f"Environment file committed: `{name}`")
    return found


def write_dashboard(reports):
    """Write a sorted SUMMARY.md leaderboard inside the private reports repo."""
    if not reports:
        return {"scored": 0, "leaks": 0}
    out = reports[0]
    health_path = out / "health.json"
    try:
        health = json.loads(health_path.read_text(encoding="utf-8", errors="replace")) if health_path.exists() else {}
        if not isinstance(health, dict):
            health = {}
    except json.JSONDecodeError:
        health = {}
    rows, leak_total = [], 0
    items = [(k, _clamp_health(v)) for k, v in health.items()]
    for name, score in sorted(items, key=lambda kv: (-kv[1], kv[0].lower())):
        report_file = out / f"{name}.md"
        leaks_count = 0
        if report_file.is_file():
            sec = re.split(r"(?m)^## Security\s*$", report_file.read_text(encoding="utf-8", errors="replace"))
            if len(sec) > 1:
                leaks_count = len(re.findall(r"(?m)^- (?:Possible key in |Environment file committed: )", sec[1]))
        leak_total += leaks_count
        flag = f"{leaks_count} leak flag(s)" if leaks_count else "clean"
        report_link = f"[{name}.md](./{name}.md)" if report_file.is_file() else "—"
        rows.append(f"| `{name}` | **{score}/100** | {flag} | {report_link} |")
    table = "\n".join(rows) if rows else "| — | — | — | — |"
    (out / "SUMMARY.md").write_text(
        "# Repository Health Dashboard\n\n"
        f"Scored repositories: **{len(health)}** | Potential secret/env flags: **{leak_total}**\n\n"
        "| Repository | Health | Secret Scan | Report |\n"
        "|---|---:|---|---|\n"
        f"{table}\n",
        encoding="utf-8",
    )
    return {"scored": len(items), "leaks": leak_total}


def _clamp_health(value):
    try:
        return max(0, min(100, int(value)))
    except (TypeError, ValueError):
        return 0


def scan(a, repo, folder, reports):
    names, shown, body = a.context(folder)
    result = brain.ask(SCAN + "\n".join([f"Repo: {repo['name']}", "Files:", *names[:300], "", body]))
    if not isinstance(result, dict):
        result = {}
    score = _clamp_health(result.get("health"))
    suggestions = result.get("suggestions") if isinstance(result.get("suggestions"), list) else []
    security = result.get("security") if isinstance(result.get("security"), list) else []
    if reports:
        out, found = reports[0], leaks(a, folder)
        bullets = lambda items: "".join(f"- {i}\n" for i in items) or "- none found\n"
        (out / f"{repo['name']}.md").write_text(
            f"# {repo['name']}\n\nHealth: {score}/100\n\n"
            f"## Suggested fixes\n{bullets(suggestions)}\n"
            f"## Security\n{bullets(found + security)}"
            + ("\nRevoke any leaked key. Deleting it does not remove it from git history.\n" if found else ""),
            encoding="utf-8",
        )
        path = out / "health.json"
        try:
            health = json.loads(path.read_text(encoding="utf-8", errors="replace")) if path.exists() else {}
            if not isinstance(health, dict):
                health = {}
        except json.JSONDecodeError:
            health = {}
        health[repo["name"]] = score
        path.write_text(json.dumps(health, indent=1) + "\n", encoding="utf-8")
    architecture = str(result.get("architecture") or "").strip()
    readme = next((n for n in shown if n.lower() == "readme.md"), None)
    if architecture and readme and not repo.get("changed"):
        old = (folder / readme).read_text(encoding="utf-8", errors="replace")
        if not re.search(r"(?im)^#+ .*architecture", old):
            a.ship(folder, repo, [(readme, f"{old.rstrip()}\n\n## Architecture\n\n{architecture}\n")],
                   "docs: add architecture section")
    return True


def issues(a, repo, folder):
    """Issues you opened and labelled `agent`: post a plan, act once you reply ok."""
    if not repo.get("has_issues"):
        return
    me, base = a.ME["login"], f"/repos/{repo['full_name']}/issues"
    for issue in a.gh("GET", f"{base}?labels=agent&creator={me}&state=open&per_page=5"):
        if "pull_request" in issue:
            continue
        number, url = issue["number"], f"{base}/{issue['number']}/comments"
        comments = [(c["user"]["login"], c["body"] or "") for c in a.gh("GET", url + "?per_page=100")]
        plans = [i for i, (_, text) in enumerate(comments) if PLAN in text]
        after = comments[plans[-1] + 1:] if plans else []
        if plans and (any(DONE in text for _, text in after)
                      or not any(who == me and text.strip().lower() == "ok" for who, text in after)):
            continue
        names, shown, body = a.context(folder)
        task = "\n".join([f"Repo: {repo['name']}", f"Task: {issue['title']}", issue["body"] or "",
                          "Files:", *names[:300], "", body])
        if not plans:
            answer = brain.ask('Plan this task in a few numbered steps, without code. JSON: {"plan": ""}\n' + task)
            plan = str(answer.get("plan") or "").strip() if isinstance(answer, dict) else ""
            if not plan:
                a.log(f"{repo['name']}: skipped empty plan for #{number}")
                continue
            if a.LIVE:
                a.gh("POST", url, {"body": f"{PLAN}\n**Plan**\n\n{plan}\n\nReply `ok` to approve."})
            a.log(f"{repo['name']}: {'posted' if a.LIVE else 'DRY RUN, would post'} a plan for #{number}")
        elif a.LIVE:
            answer = brain.ask('Carry out the approved plan in at most 3 files. Give FULL new content and only rewrite '
                               'files shown. JSON: {"files": [{"path": "", "content": ""}]}\nPlan:\n'
                               + comments[plans[-1]][1] + "\n\n" + task)
            edits = a.validate(folder, answer.get("files") or [], shown)
            done = a.ship(folder, repo, edits, f"fix: {issue['title'][:60]} (refs #{number})")
            note = "Committed. Close this issue if you're happy." if done else \
                "I couldn't make a change that passed the checks and review."
            a.gh("POST", url, {"body": f"{DONE}\n{note}"})
