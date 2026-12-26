![RoleTrail — Find the role. Tailor your CV. You submit.](docs/roletrail.svg)

# RoleTrail

**A job search and application assistant for developers.** Rank openings against your skills, build a one-page CV from verified project bullets, and review a prefilled application in Chromium. You decide when to submit.

[Quick start](#quick-start-on-windows) · [Walkthrough](#one-job-from-search-to-review) · [MCP tools](#mcp-tools) · [Privacy](#privacy) · [Technical guide](docs/guide.md)

| Discover | Tailor | Apply |
| --- | --- | --- |
| Search company feeds and job boards, with a focus on Romania and remote roles in Europe. | Compare job keywords with your profile. Choose Gemini or local ranking to select approved content. | Review Greenhouse and Lever forms in a visible browser. AI drafts have a gold outline. |
| **MiniLM + pgvector** | **Pydantic + RenderCV** | **Playwright + human review** |

## One job from search to review

Suppose a backend role asks for Python, SQL and Azure. Your profile lists Python and SQL. RoleTrail surfaces Azure as a gap and prioritizes your relevant projects. It cannot add Azure to your skills without a change to your master profile.

```mermaid
flowchart LR
    A[Discover] --> B[Shortlist] --> C[Generate CV]
    C --> D[Review in browser]
    D -->|You submit and confirm| E[Applied]
    E --> F[Interview]
    E --> G[Rejected]
```

After setup, use an ID from your ranked jobs. Here, `123` is illustrative.

```powershell
python run_pipeline.py
python -c "from db import get_top_unreported_jobs as jobs; print([(j['id'], j['title'], j['company']) for j in jobs()])"
python cli.py analyze-gap 123
python cli.py generate-cv 123 --local --preview
```

Open the PDF in `output/cvs/previews/`. Previewing leaves the application state unchanged. To proceed with a supported direct portal URL, run

```powershell
python cli.py shortlist 123
python cli.py generate-cv 123 --local
python cli.py prefill 123
```

Check the attachment and answers. Fill any gaps yourself. The browser waits for you to close the tab. Only after you have submitted manually, record the outcome with `python cli.py status 123 APPLIED --confirmed`.

## Quick start on Windows

Use Python 3.12+, PowerShell and Docker Desktop. From the repository root, create a virtual environment and local configuration.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path profile.md)) { Copy-Item profile.example.md profile.md }
if (!(Test-Path master_profile.yaml)) { Copy-Item master_profile.example.yaml master_profile.yaml }
```

1. **Start PostgreSQL with pgvector** using the [database setup](docs/guide.md#quick-start-on-windows). Set `DATABASE_URL` in `.env`. Existing RoleTrail databases can run `python migrate.py`.
2. **Replace the fictional profiles.** Describe your search in `profile.md`. Add your contact details, skills and at least three projects to `master_profile.yaml`. Each approved bullet can contain up to 170 characters.
3. **Choose a model.** Leave `GEMINI_API_KEY` empty to skip Gemini. Use `--local` for local CV selection. With a configured key, omit `--local` for Gemini selection. Initial setup may download MiniLM weights and Typst packages.

## MCP tools

Connect an MCP client using the [server configuration](docs/guide.md#antigravity-and-mcp), or run `python mcp_server.py` over stdio.

| Tool | Purpose |
| --- | --- |
| `scan_and_rank_new_jobs` | Refresh sources and rank unreported openings |
| `fetch_unreported_jobs` | Read saved results without scraping |
| `mark_as_reported` | Keep a digest from repeating job IDs |
| `analyze_job_gap` | Compare semantic fit and missing skills |
| `generate_tailored_cv` | Produce a validated one-page PDF and content summary |
| `prefill_application` | Open the review session and wait for tab closure |
| `update_application_status` | Record a decision, notes and explicitly approved answers |

## Privacy

- Keep credentials, private profiles, generated CVs, browser sessions and database exports off GitHub. Application snapshots and Q&A are stored in plaintext in PostgreSQL.
- Gemini receives job text and profile content without the contact section. Free text can still contain personal information. With a key configured, browser prefilling can request Gemini drafts even if you generated the CV locally.
- **Uploads and field edits may reach an employer before submission.** Use prefill only on trusted listings. Custom controls may need manual input. Closing the tab does not mark the application as submitted.

## Verification

Run `python -m pytest -q`. Set `TEST_DATABASE_URL` to a pgvector database for rollback-only integration tests. Browser tests intercept requests and use local forms. Live employer layouts can change.

[Explore sources, ranking weights, database setup and Q&A approval →](docs/guide.md)
