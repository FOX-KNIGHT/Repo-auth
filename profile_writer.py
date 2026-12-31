"""Once a month the agent writes your profile README from your repos and about.md. `a` is the running agent."""
import collections, datetime, hashlib, json, os, time, urllib.error
from pathlib import Path

import banner3d, brain

STYLE = os.getenv("PROFILE_STYLE") or "unique, professional, premium and imaginative, with no emoji"
LAYOUTS = ["cinematic: centered header and a two-column HTML project table",
           "editorial: left aligned, large headings, projects told as short stories",
           "terminal: shell-session code blocks for the intro, then projects as a list",
           "bento: an HTML table of uneven tiles for projects, skills and stats",
           "timeline: projects as milestones down the page",
           "gallery: a spotlight on the top project, the others in a compact row"]
MARK = "<!-- repo-agent:"
PROMPT = ("Write this developer's GitHub profile README in GitHub Markdown, with simple HTML for layout. Use ONLY the "
          "facts below: never invent roles, skills, numbers, awards or links. Include a short first-person intro, college "
          "and clubs, each featured project with one specific line, skill badges, stats and recent activity, and the "
          "portfolio link. Start with ![](./banner.svg). The only external images allowed are shields.io badges."
          '\nJSON: {"readme": "markdown", "tagline": "under 60 characters, taken only from the facts"}\n')


def gather(a, top, repos, portfolio):
    about = Path("about.md")
    return {
        "name": a.ME.get("name") or a.ME["login"],
        "github_bio": a.ME.get("bio"),
        "about_me": about.read_text(encoding="utf-8", errors="replace") if about.is_file() else "",
        "portfolio": portfolio,
        "featured_projects": [{"name": r["name"], "url": r["html_url"], "description": r["description"],
                               "language": r["language"], "topics": r.get("topics"),
                               "stars": r["stargazers_count"], "demo": r["homepage"]} for r in top],
        "public_repos": len(repos),
        "total_stars": sum(r["stargazers_count"] for r in repos),
        "languages": [k for k, _ in collections.Counter(r["language"] for r in repos if r["language"]).most_common(6)],
    }


def update(a, top, repos, portfolio):
    facts = gather(a, top, repos, portfolio)
    # One rebuild per calendar month, sooner only if you edit about.md or the style.
    key = f"{datetime.date.today():%Y-%m}-" + hashlib.sha256((facts["about_me"] + STYLE).encode()).hexdigest()[:8]
    marker = f"{MARK}{key} -->"

    login = a.ME["login"]
    path = f"/repos/{login}/{login}"
    repo, folder, old = None, None, ""
    try:
        repo = a.gh("GET", path)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
    if repo:
        folder = a.clone(repo["clone_url"])
        readme = folder / "README.md"
        old = readme.read_text(encoding="utf-8", errors="replace") if readme.is_file() else ""
        if marker in old:
            return  # already done this month

    preview, banner = Path("PROFILE_PREVIEW.md"), Path("banner.svg")
    new = preview.read_text(encoding="utf-8", errors="replace") if preview.is_file() else ""
    if marker not in new or not banner.is_file():
        facts["recently_updated"] = [r["name"] for r in sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[:4]]
        today = datetime.date.today()
        month = today.year * 12 + today.month
        previous = f"\nLast month's README follows. Use a clearly different design:\n{old}" if MARK in old else ""
        answer = brain.ask(f"{PROMPT}Style: {STYLE}\nThis month's layout: {LAYOUTS[month % len(LAYOUTS)]}\n"
                           f"Facts:\n{json.dumps(facts, indent=1)}{previous}", brain.WRITER)
        raw_readme = answer.get("readme") if isinstance(answer, dict) else None
        if not isinstance(raw_readme, str) or not raw_readme.strip():
            return a.log("profile: model returned an empty README, keeping previous version")
        text, tagline = raw_readme.strip(), str(answer.get("tagline") or "")[:60]
        if not brain.check_profile(facts, f"{text}\n\nBanner tagline: {tagline}"):
            return a.log("profile: the AI reviewer rejected the draft, so nothing changed")
        if "banner.svg" not in text:
            text = f"![](./banner.svg)\n\n{text}"
        banner.write_text(banner3d.render(facts["name"], tagline, [r["name"] for r in top], month))
        new = f"{marker}\n{text}\n"
        preview.write_text(new)
    if not a.LIVE:
        return a.log("DRY RUN profile: see PROFILE_PREVIEW.md")

    if not repo:
        a.gh("POST", "/user/repos", {"name": login, "auto_init": True})
        time.sleep(5)
        repo = a.gh("GET", path)
        folder = a.clone(repo["clone_url"])
    backup = folder / "README.original.md"
    if old and MARK not in old and not backup.exists():
        backup.write_text(old)  # keep what you wrote by hand
    (folder / "README.md").write_text(new)
    (folder / "banner.svg").write_bytes(banner.read_bytes())
    a.commit(folder, repo, "monthly profile README")
