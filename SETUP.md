# Setup guide

Everything here runs on free tiers. Replace `YOU` with your GitHub username.

## 1. Upload the code
On github.com, create an empty **public** repo named `repo-agent` (no README). Then, in the unzipped `repo-agent` folder:

    git init -b main
    git add -A
    git commit -m "repo-agent"
    git remote add origin https://github.com/YOU/repo-agent.git
    git push -u origin main

Use git rather than drag-and-drop, so the hidden `.github` folder is included. If GitHub refuses the workflow file, your git login lacks the `workflow` scope; sign in again with GitHub Desktop or a token that has it.

## 2. Create the private reports repo
Create a **private** repo named `agent-reports` and tick "Add a README".

## 3. Get three keys
- **GH_PAT**: GitHub Settings → Developer settings → Personal access tokens → Tokens (classic). Tick only `public_repo` and `workflow`. Set an expiry.
- **REPORTS_TOKEN**: same place → Fine-grained tokens. Repository access: only `agent-reports`. Permissions: Contents and Issues, read and write.
- **GEMINI_API_KEY**: Google AI Studio (aistudio.google.com) → Get API key. Use a project without billing.

## 4. Save them as secrets
In `repo-agent`: Settings → Secrets and variables → Actions → New repository secret. Add all three with exactly those names.

## 5. Turn on the portfolio
Settings → Pages → Deploy from a branch → `main`, folder `/docs`.

## 6. Check your facts
Edit `about.md`. The agent writes only from this file and your public GitHub data.

## 7. Dry run
Actions → daily-agent → Run workflow. Nothing public outside `repo-agent` changes. Afterwards, check:
- `PROFILE_PREVIEW.md`: your profile README as the agent wrote it
- `banner.svg`: the animated 3D banner, with your top projects as peaks
- `LOG.md`: changes it would make
- `agent-reports`: health scores, suggested fixes, security findings

## 8. Go live
Settings → Secrets and variables → Actions → Variables → New variable `LIVE` = `1`. It then runs daily at 06:00 IST. Delete the variable to return to dry runs.
Your profile README is replaced; a hand-written one is kept as `README.original.md`.

## Your monthly profile README
The agent rebuilds it on the first run of each month (06:00 IST on the 1st), with a new layout, banner scene and colours each time. There are five 3D scenes and four colour sets, so a pairing repeats only after 20 months. Your portfolio changes with them on the 1st. Editing `about.md` or `PROFILE_STYLE` rebuilds it on the next run. Repo upkeep still runs daily.

## LinkedIn
LinkedIn bans bots from editing profiles. The agent writes the text and banner for you to paste in, and posts only through the official API after your `ok`.

1. At developer.linkedin.com, create an app (it asks for a LinkedIn Page; a simple one is fine). Under Products, add "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect".
2. Use the Developer Portal's OAuth token generator with the scopes `openid`, `profile` and `w_member_social`. Save the token as the secret `LINKEDIN_TOKEN`. It expires after 60 days, so renew it then.
3. Each month an issue called "LinkedIn kit <month year>" appears in `agent-reports`, with `linkedin-banner.png` beside it. Paste the text into LinkedIn, upload the banner, and reply `ok` to publish the post (needs `LIVE` = `1`).

### Your current LinkedIn profile
On LinkedIn (desktop): Me → Settings & Privacy → Data privacy → Get a copy of your data, and pick the specific files. Upload only `Profile.csv`, `Positions.csv`, `Education.csv`, `Skills.csv`, `Certifications.csv` and `Projects.csv` to `agent-reports`. Don't upload the ZIP, which can hold messages and contacts. Do this before the month's first kit, or rename that month's issue to get a new draft.

The agent sends the career details in these files to Gemini, and Google may use free-tier content to improve its products.

## Optional variables
| Name | Effect |
|---|---|
| `PROFILE_STYLE` | How the profile README should read. Default: premium, no emoji. Layout and banner change monthly |
| `LINKEDIN_ROLE` | Roles your LinkedIn aims at. Default: AI engineer and full-stack developer |
| `PINNED` | Repo names (comma separated) to feature first |
| `SKIP_REPOS` | Repo names never to touch |
| `MAX_REPOS_PER_RUN` | Max repos reviewed per run (default `10`; `0` = unlimited) |
| `MODEL` | Primary Gemini model (default `gemini-3-flash-preview`) |
| `FALLBACK_MODELS` | Comma-separated fallback models (default `gemini-3.6-flash,gemini-3.8-flash`) |
| `REQUEST_INTERVAL` | Minimum seconds between Gemini calls (default `5`) |

## Using issues
Open an issue on your repo and add the label `agent`. A live run posts a plan; reply `ok` and the next run carries it out. For a new plan, edit the issue and delete the plan comment.

## Safety rules
- Code changes need a passing build or tests (Node or Python) and approval from the reviewer agent. Other repos get Markdown edits only.
- Skips forks, archived repos and repos with other contributors.
- Revoke any leaked key. Deleting it does not remove it from git history.
- Undo a commit with `git revert <sha>`.

## If a run fails
- `401` or `403`: a token is wrong, expired or missing a permission.
- `429`: the Gemini free limit; the next run picks up where this one stopped.
- Anything else: open the run under Actions and read the failed step.
