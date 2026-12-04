# adlens

adlens puts Google Ads and Meta Ads campaigns in one table, so you can compare them side by side. From the same
page you can turn three inputs (objective, daily budget, product categories) into a media plan, check and edit it,
and create a campaign on each platform (mocked). A small rule also looks at the numbers and points out a campaign
that is underperforming.

## Stack

| Part | Tools |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic 2 (plan validation), pydantic-settings (`.env`), Uvicorn |
| Database | SQLite, through Python's built-in `sqlite3` (no ORM) |
| Frontend | React 19, TypeScript, Vite, plain CSS |
| Tests and CI | pytest, GitHub Actions |

## Setup and run

You need Python 3.12 and Node 22. No API keys are needed.

**Backend** (terminal 1):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload     # http://localhost:8000, API docs at /docs
```

**Frontend** (terminal 2):

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

**Tests:**

```bash
cd backend
python -m pytest
```

Every time the backend starts, it reads the two files in `data/`, cleans them and rebuilds `backend/adlens.db`.
The app works with the defaults below. If you want to change one, copy `.env.example` to `.env` in the repo root.

| Endpoint | What it does |
|---|---|
| `GET /campaigns` | One row per campaign over a date range (by default the last 7 days of data), plus a totals row. Filters: `platform`, `campaign_type`, `status`, `start`, `end` |
| `POST /plans` | Turns the form into a media plan, or returns a 422 with a readable message |
| `POST /plans/launch` | Takes the plan (edited in the preview, if you changed it) and creates the campaigns on Google and Meta (mocked) |
| `GET /insights` | Runs the insight rule on the last 7 days |

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_PATH` | `backend/adlens.db` | The SQLite file, relative to the repo root |
| `DATA_DIR` | `data` | The folder with the two provided files |
| `EUR_USD_RATE` | `1.0957` | 1 EUR = X USD. The ECB reference rate of 27 Nov 2026, the last business day in the data. USD amounts are divided by it |
| `SIMULATE_FAILURE` | `none` | `none`, `google` or `meta`: makes campaign creation fail on that platform, so you can see how a failure looks |
| `VITE_API_URL` | `http://localhost:8000` | Frontend only (set it in `frontend/.env`) |

## What is real and what is mocked

**Real:** reading and cleaning both files, the SQLite database, every number on the dashboard and the totals,
generating and validating the plan, the request body for each platform, and the insight rule.

**Mocked:** the calls to the Google Ads and Meta APIs. For each platform, the backend logs the request body it
would send, gives the campaign a mock ID (like `mock-google-1a2b3c4d`), saves it as `created` or `failed`, and
shows it in the dashboard with zero metrics. There is no OAuth, and the final URL and the image are placeholders.

## Decisions and trade-offs

- **One shared shape, one loader per platform.** `loading/google.py` and `loading/meta.py` each turn their
  platform's format into the same `MetricRow`. After that point, the database, the API and React don't need to know
  which platform a row came from.
- **USD is converted to EUR** with one ECB rate (divide by 1.0957), and I keep the original amount and currency
  too. Without this, dollars would be added to euros. The trade-off: one rate for all 14 days instead of a daily rate.
- **For Meta clicks I use the `clicks` column** (all clicks), not `inline_link_clicks` (about half of them). It is
  the number Meta's own `ctr` column is based on, and it is closest to what Google reports. The trade-off: Meta's CTR
  looks higher than a link-click CTR would.
- **An empty cell becomes NULL, and a written 0 stays 0.** "Not reported" and "zero" mean different things.
- **Two tables:** `campaigns` (the latest name and status) and `daily_metrics` (one row per campaign per day, with
  `UNIQUE(platform, campaign_id, date)`). This way a renamed campaign stays one campaign. I used plain `sqlite3`
  without an ORM, because two tables didn't need one. The data tables are rebuilt from the files on every start, so
  there are no migrations. Created campaigns live in a separate table that is never rebuilt, so they are kept.
- **Totals are computed in the backend**, from the same filtered query as the rows. The CTR of a total is
  sum(clicks) / sum(impressions), never an average of CTRs. Sorting happens in the browser.
- **"Last 7 days" counts back from the newest date in the data** (23 to 29 Nov 2026), not from today.
- **Conversion Value column:** it shows EUR when the platform reports a value, and the number of conversions
  otherwise ("55 leads"). The totals row shows the EUR total with the leads underneath, because the two can't be added.
- **The plan comes from rules and templates, not an LLM.** It always works, gives the same plan for the same input
  and needs no key, so the LLM retry and fallback from the brief don't apply here. The trade-off: the ad text is less
  varied.
- **The budget is split in whole cents.** Sales goes 60% to Google and 40% to Meta, Leads 40 / 60. Meta gets
  "total minus Google", so the two parts always add up exactly (99.99 → 59.99 + 40.00). Each platform needs at least
  EUR 5/day.
- **Money units only change inside the mappers:** Google's `amountMicros` (EUR × 1,000,000) and Meta's
  `daily_budget` (cents). Both are integers built from cents, never from floats.
- **Leads objective:** the brief describes the mappers for Sales only. For Leads I chose Google
  `MAXIMIZE_CONVERSIONS` and Meta `OUTCOME_LEADS` with `LEAD_GENERATION`. Both request bodies ask for the campaigns
  to start paused, so nothing would spend money before a person has checked them.
- **Countries** come from a short list (GR, CY, DE, FR, IT, ES, NL, GB, US), so a code like `ZZ` is refused.
- **Insight rule:** a campaign is flagged when its CTR is below `LOW_CTR_RATIO` (0.5) × its platform's average CTR
  and it has at least `MIN_IMPRESSIONS` (1,000). Both are named constants, so they are easy to change. The rule
  always runs on all campaigns of the last 7 days, whatever filters the table has. On this data it flags one
  campaign: Meta `Sales | Fitness Apparel | Broad` (0.56% vs 1.89%).
- **`campaign_type` means two different things:** the channel on Google (pmax, search) and the objective on Meta
  (sales, leads). I kept the field as the brief defines it and note the difference here.

## Data problems and how I handled them

| # | File | Problem | How I handled it |
|---|---|---|---|
| 1 | Google | `costMicros` is in micros (EUR × 1,000,000) | Divided by 1,000,000 |
| 2 | Google | `costMicros`, `impressions` and `clicks` are strings | Converted to numbers |
| 3 | Google | `PMax \| Sports Bags` has two identical rows on 2026-11-25 | Kept once and logged. 7-day spend is €167.08 (it would be €201.59 if counted twice) |
| 4 | Google | Campaign 21458730011 is renamed to `PMax \| Running Shoes \| GR` on 2026-11-25 | Grouped by ID, with the latest name shown |
| 5 | Google | `Search \| Gym Equipment` is paused from 2026-11-25 (no rows after that) | Its status is paused, but its €73.07 in the 7 days still counts |
| 6 | Google | `conversions` are fractions (because of attribution, e.g. 48.51) | Kept as decimals |
| 7 | Meta | The last line is a "Total" row with no campaign ID | Skipped. The 140 rows I keep add up exactly to it (2,019,356 impressions, 39,170 clicks) |
| 8 | Meta | Account `act_552019384417` is in USD (2 campaigns) | Converted to EUR, with the original amount kept. US Running Shoes: $887.47 → €809.96 |
| 9 | Meta | The `ctr` column is a percentage (2.28, not 0.0228) | Not used. CTR is computed from clicks and impressions |
| 10 | Meta | Two click columns: `clicks` and `inline_link_clicks` | `clicks` is used (see the decisions above) |
| 11 | Meta | Leads campaigns have empty purchase cells | Stored as NULL. Their conversions are the lead count |
| 12 | Meta | `Sales \| Kids Sportswear` has 0 impressions on 27 and 28 Nov | CTR is 0 there, with no division by zero |
| 13 | Meta | Campaign IDs are too large for JavaScript to hold exactly (…471 and …472 would become the same number) | IDs are text everywhere: in SQLite, in the JSON and in TypeScript |
| 14 | Both | Spend, value, leads and conversions are reported differently | One shared schema. The value column shows EUR or the lead count, and never adds the two together |

## Verified numbers (last 7 days, 23 to 29 Nov 2026)

| | Spend | Impressions | Clicks | CTR | Value |
|---|---|---|---|---|---|
| Google | €3,524.31 | 351,210 | 7,164 | 2.04% | €23,827.95 |
| Meta (USD converted) | €6,654.52 | | | | €18,052.16 + 130 leads |
| All | €10,178.83 | | | | €41,880.11 |

The tests in `backend/tests` check these numbers against the files.

## Project structure

```
backend/app/
  loading/    read the two files into MetricRow (google.py, meta.py, models.py)
  database.py SQLite tables and loading them
  api/        FastAPI routes: campaigns, plans, insights
  planning/   plan schema (Pydantic) and the rule-based planner
  mapping/    map_to_google / map_to_meta and the mocked launch
  insights/   the insight rule
backend/tests/   pytest, one file per module
frontend/src/    App, CampaignTable, CreateCampaignsModal, InsightsPanel, api.ts
```

## Optional extras I added

- **Editing the plan in the preview:** you can change the headlines, descriptions and primary text before
  Create All, with a character counter on each (keywords are shown but not editable). The backend validates the
  edited plan again.
- **CI:** GitHub Actions runs the backend tests, and lints and builds the frontend, on every push
  (`.github/workflows/tests.yml`).

## What I would do with more time

- An LLM planner on top of the rules, with schema validation, one retry, and the rule-based plan as a fallback.
- Editing or pausing a created campaign (a mocked update on each platform).
- Keeping the table filters in the URL, so they survive a refresh and can be shared.
- A date range picker in the UI (the API already accepts `start` and `end`) and a chart comparing Google and Meta.
- Daily exchange rates instead of a single rate.
- Database migrations (e.g. Alembic) instead of rebuilding from the files.
- Frontend tests, and an insight that only compares campaigns of the same type (search CTR is naturally higher
  than PMax).

## How I used AI tools

I used Claude Code as a coding assistant. This is how we split the work:

- **Me:** the plan and the order of the steps; every decision in "Decisions and trade-offs" (which exchange rate,
  which clicks, empty vs 0, the budget split, the insight thresholds, the country list); reviewing every change
  before it went in; checking the brief against the app and asking for what was missing (for example the separate
  Platform / Type / Status columns, created and failed campaigns in the dashboard, refusing unknown countries);
  checking the dashboard numbers against the verified totals; running the tests and making every commit.
- **Claude:** first drafts of the code and tests for each step, a first pass over the data files to find anomalies,
  and explanations whenever I asked for them.

Every data problem above was confirmed against the raw files before I decided how to handle it, and the numbers in
the tests come from those checks.
