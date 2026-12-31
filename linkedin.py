"""Monthly LinkedIn kit. LinkedIn bans bots from editing profiles, so the agent drafts your profile text and banner
for you to paste in, and publishes the post through LinkedIn's official API only after you reply `ok`."""
import csv, datetime, json, os, re, urllib.error

import banner3d, brain, features

API = "https://api.linkedin.com/v2"
ROLE = os.getenv("LINKEDIN_ROLE") or "AI engineer and full-stack developer"
# The only files and columns read from your data export. Messages and contacts are never opened.
EXPORT = {"profile.csv": ("headline", "summary", "industry"),
          "positions.csv": ("company name", "title", "description", "started on", "finished on"),
          "education.csv": ("school name", "degree name", "start date", "end date", "activities"),
          "skills.csv": ("name",),
          "certifications.csv": ("name", "authority", "started on"),
          "projects.csv": ("title", "description", "url")}
PROMPT = ("Write this developer's LinkedIn kit, aimed at target_roles without claiming a job they don't hold. Use ONLY "
          "the facts below: never invent roles, skills, numbers or results. Where linkedin_export has data, improve on "
          "the current headline and About, and keep positions, education and certifications exact.\n"
          'JSON: {"headline": "under 220 characters", "about": "first person, under 2000 characters", '
          '"projects": [{"name": "", "text": "two sentences"}], "skills": [""], '
          '"post": "under 1200 characters about the featured projects, with the portfolio link", '
          '"banner": "under 45 characters"}\nFacts:\n')
POST = re.compile(r"<!--post-->\s*(.*?)\s*<!--/post-->", re.S)


def read_export(folder):
    """Whitelisted columns from whichever export CSVs you uploaded to the private reports repo."""
    data = {}
    for path in folder.rglob("*"):
        columns = EXPORT.get(path.name.lower())
        if not columns:
            continue
        with path.open(encoding="utf-8-sig", newline="", errors="replace") as file:
            rows = [{k.strip().lower(): v for k, v in row.items() if k and v and k.strip().lower() in columns}
                    for row in csv.DictReader(file)]
        data[path.stem.lower()] = [row for row in rows if row][:40]
    return data


def banner_png(facts, month, line):
    """1584x396, LinkedIn's background size. The left side stays clear for your photo."""
    import cairosvg
    from html import escape
    bg, *_, ink = banner3d.PALETTES[month % len(banner3d.PALETTES)]
    scene = banner3d.render("", "", [p["name"] for p in facts["featured_projects"]], month).replace(
        'viewBox="0 0 1200 360"', 'x="264" width="1320" height="396" viewBox="0 0 1200 360"', 1)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1584" height="396"><rect width="1584" height="396" fill="{bg}"/>'
           f'{scene}<g font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="{ink}">'
           f'<text x="430" y="92" font-size="54" font-weight="700">{escape(facts["name"])}</text>'
           f'<text x="432" y="132" font-size="24">{escape(line[:45])}</text></g></svg>')
    return cairosvg.svg2png(bytestring=svg.encode())


def kit_body(d):
    if not isinstance(d, dict):
        d = {}
    items = [p for p in (d.get("projects") or []) if isinstance(p, dict) and p.get("name")]
    projects = "\n".join(f"- **{p['name']}**: {p.get('text', '')}" for p in items)
    skills = [str(s) for s in (d.get("skills") or []) if s]
    return ("LinkedIn doesn't let bots edit profiles, so paste these in yourself.\n\n"
            f"### Headline\n{str(d.get('headline') or '')[:220]}\n\n### About\n{str(d.get('about') or '')[:2600]}\n\n"
            f"### Projects\n{projects}\n\n### Skills\n{', '.join(skills)}\n\n### Background photo\n"
            "Upload `linkedin-banner.png` from this repo.\n\n### Post\nEdit the post if you like, then reply `ok` "
            f"and the next live run publishes it.\n\n<!--post-->\n{str(d.get('post') or '')[:2900]}\n<!--/post-->")


def publish(a, text):
    token = os.getenv("LINKEDIN_TOKEN")
    if not token:
        return "No `LINKEDIN_TOKEN` is set, so copy the post into LinkedIn yourself."
    headers = {"Authorization": f"Bearer {token}", "X-Restli-Protocol-Version": "2.0.0"}
    try:
        me = a.http("GET", f"{API}/userinfo", headers=headers)["sub"]
        a.http("POST", f"{API}/ugcPosts", {
            "author": f"urn:li:person:{me}", "lifecycleState": "PUBLISHED",
            "specificContent": {"com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text}, "shareMediaCategory": "NONE"}},
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}}, headers)
    except urllib.error.HTTPError as error:
        return (f"LinkedIn refused the post (HTTP {error.code}). Tokens last 60 days: "
                "renew `LINKEDIN_TOKEN`, then reopen this issue.")
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as error:
        return f"LinkedIn post failed ({type(error).__name__}). Copy the post manually or reopen this issue to retry."
    return "Posted to LinkedIn."


def run(a, facts, reports):
    """Draft this month's kit as an issue in the private reports repo, and post it once you approve."""
    if not reports:
        return

    def gh(method, url, body=None):
        return a.http(method, f"https://api.github.com/repos/{a.ME['login']}/agent-reports/issues{url}", body,
                      {"Authorization": f"Bearer {os.environ['REPORTS_TOKEN']}"})

    today = datetime.date.today()
    title = f"LinkedIn kit {today:%B %Y}"
    issue = next((i for i in gh("GET", "?state=all&per_page=50") if i["title"] == title), None)
    if not issue:
        export = read_export(reports[0])
        facts = {**facts, "target_roles": ROLE, "linkedin_export": export}
        draft = brain.ask(PROMPT + json.dumps(facts, indent=1), brain.WRITER)
        if not brain.check_profile(facts, json.dumps(draft)):
            return a.log("linkedin: the reviewer rejected the draft; trying again next run")
        (reports[0] / "linkedin-banner.png").write_bytes(banner_png(facts, today.year * 12 + today.month, str(draft.get("banner") or ROLE)))
        features.save_reports(a, reports)
        note = "" if export else "\n\n_No export files found, so this draft uses GitHub and about.md only._"
        gh("POST", "", {"title": title, "body": kit_body(draft) + note})
        return a.log("linkedin: this month's kit is waiting in agent-reports")
    if issue["state"] != "open" or not a.LIVE:
        return
    comments = gh("GET", f"/{issue['number']}/comments?per_page=100")
    if not any(c["user"]["login"] == a.ME["login"] and c["body"].strip().lower() == "ok" for c in comments):
        return
    post = POST.search(issue["body"].replace("\r\n", "\n"))
    if not post:
        return a.log("linkedin: the post markers are missing from the issue")
    gh("PATCH", f"/{issue['number']}", {"state": "closed"})  # close first, so it can never post twice
    gh("POST", f"/{issue['number']}/comments", {"body": publish(a, post.group(1))})
