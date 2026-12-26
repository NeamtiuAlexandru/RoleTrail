# RoleTrail technical guide

Find entry-level software roles across Romania and remote opportunities in Europe.
Run a scan from Python or connect Antigravity through FastMCP to get a ranked
digest and mark jobs as reported. Copy the fictional template to the ignored
`profile.md` and customize it locally. Location weights are set in `ranking.py`.

## Quick start on Windows

Use Python 3.12+, Docker Desktop and PowerShell from the repository root.
For a new local database, replace `CHANGE_ME` with a local password and
use the same password in the connection string in `.env`.

```powershell
docker run -d --name job-searcher-db -e POSTGRES_PASSWORD=CHANGE_ME -e POSTGRES_DB=job_searcher -p 127.0.0.1:5432:5432 -v job-searcher-data:/var/lib/postgresql/data pgvector/pgvector:pg16
docker exec job-searcher-db pg_isready -U postgres -d job_searcher
```

Once PostgreSQL accepts connections, initialize the schema and install the dependencies.

```powershell
Get-Content -Raw schema.sql | docker exec -i job-searcher-db psql -v ON_ERROR_STOP=1 -U postgres -d job_searcher
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path profile.md)) { Copy-Item profile.example.md profile.md }
```

Set `DATABASE_URL` to match the host port, user, password and database.
If you already have the database, reuse it and its existing port (for example
5433). Cross-platform deduplication requires no schema migration.
Keep credentials in the ignored `.env` file.

```powershell
.\.venv\Scripts\python.exe run_pipeline.py
```

The first run downloads the sentence-transformers model. The CLI saves jobs
and scores in PostgreSQL. Use the MCP tools below to retrieve a digest.

## Where jobs come from

| Source | Coverage |
| --- | --- |
| SmartRecruiters | Bosch Group, Endava, Continental, Accesa, Eurofins, Coface, Deloitte Romania, Ubisoft, Aumovio, Evolution |
| Company feeds | Amazon Jobs Romania, Garmin Cluj via Workable, Linear via Ashby |
| Job boards | Indeed and LinkedIn via JobSpy, PeViitor, Remotive |
| Other recruiting platforms | Greenhouse and Lever boards configured in scraper.py, optional Workday board |

Availability and formats vary by employer. A successful response may have
zero qualifying jobs. SmartRecruiters descriptions are fetched after title
filtering. For optional Workday support, set `WORKDAY_BOARD` to a public
board such as `https://tenant.wd5.myworkdayjobs.com/Careers`. The connector
requests the first 20 results for Romania. Leave it empty to disable it.

## How duplicates are handled

1. A unique URL and a SHA-256 hash of title, company and URL protect against
   exact repeats. Within a scan, distinct URLs with longer descriptions are
   considered first.
2. Across platforms, compare normalized company, title and location within
   45 days of first discovery. For example, “Jr. C++ Developer” at Bosch in
   Cluj and “Junior C++ Developer” at Bosch Group in Cluj-Napoca match even
   with different links. C# and C++ stay distinct.
3. Keep the existing record on subsequent scans. When reading older data,
   suppress copies of previously reported jobs and select the highest
   scoring remaining copy before applying the digest limit. Existing rows
   are preserved.

This heuristic can miss rewritten titles and can merge distinct openings with
identical details across platforms. Missing locations and unknown companies
skip cross-platform matching. Distinct URLs from the same platform are kept.

## Ranking and caching

| Component | Weight |
| --- | ---: |
| Technology overlap with profile.md | 35% |
| Experience and student fit | 25% |
| Semantic similarity using all-MiniLM-L6-v2 | 20% |
| Location preference | 10% |
| Freshness since first discovery, halving every 14 days | 10% |

Roles without software signals or matching skills receive a 0.45 multiplier.
The score is a ranking heuristic. Short descriptions can reduce accuracy.
Unreported jobs are rescored each scan using stored 384-dimensional pgvector
embeddings. Only new descriptions need encoding.

LinkedIn reuses filtered results for six hours for the same keywords.
HTTP 429 pauses direct LinkedIn searches for 24 hours across restarts.
The local state lives in `.linkedin-cache.json`. Set `LINKEDIN_DIRECT=0`
to skip LinkedIn. Other sources continue independently.

## Antigravity and MCP

Replace both paths with absolute paths on your computer in the MCP configuration.
Restart the server after changing code or environment variables.

```json
{
  "mcpServers": {
    "roletrail": {
      "command": "C:/path/to/roletrail/.venv/Scripts/python.exe",
      "args": ["C:/path/to/roletrail/mcp_server.py"]
    }
  }
}
```

| Tool | Purpose |
| --- | --- |
| scan_and_rank_new_jobs | Scan, rank and return unreported jobs |
| fetch_unreported_jobs | Read the last saved scores without scraping |
| mark_as_reported | Mark only the IDs actually shown to the user |

The first two tools default to 15 jobs and a minimum score of 0.35.
For a shorter daily digest, try `limit=10` and `min_score=0.60`.
Configure scheduling in your agent. A local scan requires the computer,
MCP server and PostgreSQL to be available.

## Offline tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover
```

Tests cover deduplication, scoring, LinkedIn caching and cooldown, and a
simulated Workday response. They do not require a live job board.

## Application tracking and tailored CVs

For existing pgvector databases on PostgreSQL 14+, run `python migrate.py` once.
Fresh installations using schema.sql already have both tables. Keep profile.md for
matching. Copy master_profile.example.yaml to master_profile.yaml only if the
private file does not exist. Replace the examples with verified facts.
Each project needs tags and one or more bullet IDs. Provide at least three
projects. Each approved bullet is at most 170 characters.

Use the virtual environment from the repository root. Replace 29 with a job ID.

```python
from cv_engine.service import analyze_job_gap, generate_tailored_cv

print(analyze_job_gap(29))
print(generate_tailored_cv(29, local=True, preview=True))
```

Previews use output/cvs/previews and leave applications unchanged.
Local selection ranks projects and skills by keyword overlap and uses the
first summary. Required vs preferred is a line-based heuristic. The raw cosine
uses the master profile and can differ from the existing combined ranking.
RenderCV may fetch Typst packages on first use.

For a real CV, shortlist the job before generating it.

```python
from db import get_connection
from applications.service import shortlist
from cv_engine.service import generate_tailored_cv

with get_connection() as conn:
    shortlist(conn, 29)
result = generate_tailored_cv(29, local=True)
print(result["path"])
```

Omit local=True to send the job description, gap results and profile excluding
the contact section to Gemini. Configure GEMINI_API_KEY and GEMINI_MODEL in
.env first. Google may redirect the deprecated gemini-2.5-flash ID to a newer
model with different pricing. Check https://ai.google.dev/gemini-api/docs/deprecations.
The service accepts only canonical IDs and skill strings. Generation requires
SHORTLISTED and refuses to overwrite an existing final PDF. Successful rendering
records the selected profile, path and SHA-256 and advances to CV_GENERATED.

Use applications.qa_bank.save(conn, Answer(...)) for approved answers only.
Supply question_text, answer_text and category. Use search(conn, question,
category) for candidates ordered by cosine similarity. Verify context and
eligibility before using any answer. Application notes and answers are stored
in PostgreSQL as plaintext. No submission is automated.

Run `python -m pytest -q`. Set TEST_DATABASE_URL to a pgvector database with
schema creation privileges to include rollback-only database tests. The
database must have the vector extension installed. Keep private profiles,
PDFs, .env and database backups out of version control.

## Browser review, CLI and MCP

Install Chromium once with `python -m playwright install chromium`.
Run the following commands in the activated environment. Substitute a real job
ID with a direct Greenhouse or Lever URL. Use only sites you trust. Uploads and
form changes may reach the employer before submission.

```powershell
python cli.py analyze-gap 123
python cli.py shortlist 123
python cli.py generate-cv 123
python cli.py prefill 123
```

Generate with `--local` for offline selection or `--preview` for a draft without
state changes. Prefill uses the saved snapshot and checks the PDF hash. Provide
explicit contact.given_name and contact.family_name for split name fields.
The browser tries profile values, approved Q&A by category, then Gemini for
open questions. Gemini receives the question, job description and selected CV
without its contact section. Check every answer, especially gold AI drafts.
Complete missing fields and custom dropdowns yourself. Review the attachment.
Only you click Submit. Close the tab to end the command. Closing without
submitting leaves the record READY_TO_APPLY and allows a retry.

After you have actually submitted the form, run

```powershell
python cli.py status 123 APPLIED --confirmed --notes "Submitted manually"
python cli.py status 123 INTERVIEW
```

Optionally add `--approved-answers output/approved.json` to the APPLIED command.
Use an array of objects with question_text, answer_text and category. Only
include the final answers you explicitly approve for reuse. Categories are
authorization, relocation, availability, salary, language, links and general.
Edits in the browser aren't automatically learned. Browser sessions under
output/browser contain sensitive cookies. Daily attempt counters in output/limits
default to 10 attempts per local day. See .env.example for delay settings.

Restart the MCP server to load analyze_job_gap, generate_tailored_cv,
prefill_application and update_application_status. Use status SHORTLISTED first.
Prefill blocks until you close the review tab. For APPLIED, pass confirmed=true
only after manual submission. Optional approved_answers uses the same JSON shape.
