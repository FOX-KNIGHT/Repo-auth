# Repo-auth (`repo-agent`)

Automated daily GitHub maintenance agent, monthly 3D profile README & SVG banner generator, LinkedIn content kit drafter, and GitHub Pages portfolio builder powered by **Google ADK** and **Gemini**.

- **Live portfolio:** https://fox-knight.github.io/Repo-auth/
- **Setup guide:** [SETUP.md](./SETUP.md)
- **Profile facts:** [about.md](./about.md)
- **Activity log:** [LOG.md](./LOG.md)

## What it does
- **Safe daily repo upkeep ([agent.py](./agent.py)):** Scans owned non-fork, non-archived repositories (batch-capped via `MAX_REPOS_PER_RUN`, prioritizing `PINNED` and unreviewed repos), fills missing descriptions/topics, adds CI workflows, runs Docker-sandboxed build/test checks, and requires AI reviewer approval before committing.
- **Resilient Gemini client ([brain.py](./brain.py)):** Retries transient `5xx`/rate-limit errors with backoff, falls back across `gemini-3.8-flash` → `gemini-3.6-flash` → `gemini-3-flash-preview`, strips fenced JSON, and triggers a clean quota circuit breaker when all models hit daily limits.
- **Private health & security reports ([features.py](./features.py)):** Writes per-repo Markdown assessments, `health.json`, and an auto-sorted `SUMMARY.md` leaderboard to the private `agent-reports` repo (detecting `AIza...`, `AQ.`, GitHub, AWS, OpenAI, and PEM key patterns without printing secret values).
- **Monthly profile & LinkedIn kit ([profile_writer.py](./profile_writer.py), [banner3d.py](./banner3d.py), [linkedin.py](./linkedin.py)):** Rebuilds the profile README, animated 3D SVG banner, portfolio theme, and LinkedIn draft issue once per month (backing up any hand-written profile README to `README.original.md`).
- **Observability:** Writes a concise daily digest to the GitHub Actions job summary (`$GITHUB_STEP_SUMMARY`) and checkpoints processed repos in `state.json` even if a later improvement call fails.

## Running tests
```bash
python3 -m py_compile agent.py banner3d.py brain.py features.py linkedin.py profile_writer.py
python3 -m unittest discover -s tests -v
```

## Key Actions variables
| Variable | Default | Effect |
|---|---|---|
| `LIVE` | unset (dry run) | Set to `1` to enable live commits and profile updates |
| `PINNED` | — | Comma-separated repos to feature and prioritize first |
| `SKIP_REPOS` | — | Comma-separated repos to skip |
| `MAX_REPOS_PER_RUN` | `10` | Max repos reviewed per run (`0` = unlimited) |
| `MODEL` | `gemini-3.8-flash` | Primary Gemini model |
| `FALLBACK_MODELS` | `gemini-3.6-flash,gemini-3-flash-preview` | Comma-separated fallback models |
| `REQUEST_INTERVAL` | `5` | Minimum seconds between Gemini calls |
| `PROFILE_STYLE` | premium, no emoji | Tone/style override for the monthly profile README |
| `LINKEDIN_ROLE` | AI engineer and full-stack developer | Target roles for the monthly LinkedIn kit |

See [SETUP.md](./SETUP.md) for required secrets (`GH_PAT`, `REPORTS_TOKEN`, `GEMINI_API_KEY`) and full setup steps.
