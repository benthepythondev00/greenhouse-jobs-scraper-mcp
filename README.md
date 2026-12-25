# Greenhouse Jobs Scraper MCP Wrapper Kit (MIT)

Greenhouse Jobs Scraper MCP is an open-source, MIT-licensed Model Context Protocol (MCP) stdio wrapper and hosted MCP configuration kit for the [Greenhouse Jobs Scraper - Tech Hiring Data](https://apify.com/benthepythondev/greenhouse-jobs-scraper) Actor on Apify. It connects Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, Codex CLI, and OpenAI Agents SDK to live Greenhouse ATS job boards through the official public job board API without login or Greenhouse API keys, returning job titles, companies, departments, locations, remote eligibility (`remote_scope`, `is_hybrid`, `visa_sponsorship`, `timezone_requirement`), employment type, posted dates, full descriptions, and direct apply links.

- **Runtimes:** Zero-dependency Node.js (`>= 18`, `src/server.mjs`) and Python (`>= 3.10`, `python/greenhouse_jobs_mcp.py`)
- **Apify Actor:** [benthepythondev/greenhouse-jobs-scraper](https://apify.com/benthepythondev/greenhouse-jobs-scraper) (Actor ID `HN8pSRqEKoUIcWVcS`, 1,428 total runs, 159 users, 71/71 runs succeeded over the last 30 days)
- **Hosted Apify MCP:** `https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper`
- **REST Endpoint:** `POST https://api.apify.com/v2/acts/benthepythondev~greenhouse-jobs-scraper/run-sync-get-dataset-items?clean=true&format=json`
- **Companion templates:** [n8n and Make.com workflow templates](https://github.com/benthepythondev00/greenhouse-jobs-scraper-n8n-make-templates)
- **License:** MIT (`LICENSE`)
- **Author:** [benthepythondev00](https://github.com/benthepythondev00)
- **Last verified:** 2026-12-25 (live Apify run `G9gTgZky90ptD9Xzt`, dataset `ltALULyxLIJvBqeCk`, 3 Stripe engineering jobs with descriptions and remote eligibility fields)

## Why use this instead of writing a custom Greenhouse scraper?

| Requirement | DIY Greenhouse Script | Greenhouse Jobs Scraper on Apify |
|---|---|---|
| Multi-company fan-out | Writing retry loops, rate-limit backoff, and 404/429 handling across 40+ boards | Built-in retries, pacing, and 40+ pre-configured tech boards or up to 50 custom company tokens per run |
| HTML description cleanup | Stripping nested HTML entities and tags from Greenhouse `content` payloads | Clean plain-text `job_description` plus standardized `employment_type` and `employmentTypeSource` |
| Remote eligibility parsing | Manually checking whether "Remote" means worldwide, US-only, EMEA, or hybrid | Built-in `remote_scope`, `is_hybrid`, `visa_sponsorship`, and `timezone_requirement` extraction and `remoteScope` filtering |
| Empty filter billing | Paying compute when no roles match your keywords | Filtered-out jobs are never saved or charged; empty runs return a clean `no_results` marker |
| Pricing predictability | Managing servers, proxies, and scheduling infrastructure | Pay-per-event: $1.90 per 1,000 jobs on Free ($1.52 on Gold+) plus $0.00005 per GB actor start |

This project is an independent open-source wrapper and is not affiliated with Greenhouse Software, Inc.

## What tools does this MCP server provide?

| Tool | Purpose | Key arguments |
|---|---|---|
| `search_greenhouse_jobs` | Search open jobs across 1 to 50 Greenhouse company board tokens with title keyword, location, remote-only, and remote-scope filters | `companies`, `keywords`, `location`, `remoteOnly`, `maxResults`, `includeDescription`, `remoteScope`, `maxTotalChargeUsd` |
| `find_remote_eligible_jobs` | Fetch Greenhouse jobs with `includeDescription: true` and filter by real remote eligibility (`remote_scope`, `is_hybrid`, `visa_sponsorship`, `timezone_requirement`) | `companies`, `keywords`, `remoteScope`, `excludeHybrid`, `requireVisaSponsorship`, `maxResults`, `maxTotalChargeUsd` |
| `monitor_company_departments` | Group open roles by `company_token` and `departments`, sorted newest first by `posted_date` for recruiting and B2B hiring triggers | `companies`, `keywords`, `location`, `remoteOnly`, `maxResults`, `maxTotalChargeUsd` |
| `summarize_greenhouse_hiring` | Aggregate a Greenhouse scrape into company counts, top departments, top locations, remote vs hybrid share, `remote_scope` breakdown, `visa_sponsorship` breakdown, and newest open role | `companies`, `keywords`, `location`, `remoteOnly`, `includeDescription`, `maxResults`, `maxTotalChargeUsd` |

## Quick start (2 minutes)

1. Get your Apify API token from [Apify Console Integrations](https://console.apify.com/settings/integrations) and inspect the Actor on [Apify Store](https://apify.com/benthepythondev/greenhouse-jobs-scraper).
2. Clone this repository (zero `npm install` or `pip install` needed):

```bash
git clone https://github.com/benthepythondev00/greenhouse-jobs-scraper-mcp.git
cd greenhouse-jobs-scraper-mcp
```

3. Run the offline test suite to verify both runtimes:

```bash
node --test tests/test_wrapper.mjs
python3 -m unittest discover -s tests -p "test_*.py" -v
```

4. Add the server to your MCP client using the copy-paste configs below, or connect directly to the hosted Apify MCP endpoint without cloning.

## Copy-paste MCP client configs

Ready-to-use config files live in `configs/`.

### Claude Desktop (`configs/claude-desktop.json`)

```json
{
  "mcpServers": {
    "greenhouse-jobs-scraper": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/src/server.mjs"],
      "env": {
        "APIFY_TOKEN": "YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### Claude Code (`configs/claude-code.md`)

Local stdio wrapper:

```bash
claude mcp add greenhouse-jobs-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- node "/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/src/server.mjs"
```

Or hosted Apify MCP (Streamable HTTP, no local clone):

```bash
claude mcp add --transport http greenhouse-jobs-scraper \
  "https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper" \
  --header "Authorization: Bearer YOUR_APIFY_TOKEN"
```

### Cursor (`configs/cursor.mcp.json`) and Windsurf (`configs/windsurf.mcp.json`)

```json
{
  "mcpServers": {
    "greenhouse-jobs-scraper": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/src/server.mjs"],
      "env": {
        "APIFY_TOKEN": "YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### VS Code (`configs/vscode.mcp.json`)

Copy `configs/vscode.mcp.json` into `.vscode/mcp.json`. VS Code prompts for `APIFY_TOKEN` securely instead of storing it in plaintext.

### Codex CLI (`configs/codex-cli.toml`)

```toml
[mcp_servers.greenhouse-jobs-scraper]
command = "node"
args = ["/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/src/server.mjs"]

[mcp_servers.greenhouse-jobs-scraper.env]
APIFY_TOKEN = "YOUR_APIFY_TOKEN"
```

### ChatGPT / OpenAI Responses API (`configs/chatgpt-responses-api.json`) and OpenAI Agents SDK (`configs/openai-agents-sdk.py`)

Use `configs/chatgpt-responses-api.json` for direct hosted Streamable HTTP MCP calls, or `configs/openai-agents-sdk.py` to attach the local stdio server to an OpenAI Agents SDK agent.

## Live sample output (verified 2026-12-25)

The full 3-job dataset from live Apify run `G9gTgZky90ptD9Xzt` (dataset `ltALULyxLIJvBqeCk`, input `{"companies":["stripe"],"keywords":["engineer"],"maxResults":3,"includeDescription":true}`) is saved in `examples/live-sample-jobs.json`. Excerpt for job `8311069`:

```json
{
  "job_id": "8311069",
  "job_title": "Android Engineer, Identity ",
  "company_name": "Stripe",
  "company_token": "stripe",
  "location": "Seattle, WA; San Francisco, CA; New York City, NY",
  "remote_flag": false,
  "employment_type": null,
  "employmentTypeSource": null,
  "departments": ["8215 Identity - Eng"],
  "posted_date": "2026-12-15T17:31:49-05:00",
  "job_url": "https://stripe.com/jobs/search?gh_jid=8311069",
  "source": "Greenhouse",
  "remote_scope": "country:US",
  "is_hybrid": false,
  "visa_sponsorship": "unspecified",
  "timezone_requirement": null
}
```

## Apify pay-per-event pricing

Verified from [Greenhouse Jobs Scraper on Apify](https://apify.com/benthepythondev/greenhouse-jobs-scraper) on 2026-12-25:

| Apify Plan | Per Saved Job (`apify-default-dataset-item`) | Per 1,000 Jobs | Actor Start (`apify-actor-start`, per GB) |
|---|---|---|---|
| Free | $0.0019 | $1.90 | $0.00005 |
| Starter / Bronze | $0.00171 | $1.71 | $0.000045 |
| Scale / Silver | $0.001615 | $1.62 | $0.0000425 |
| Business / Gold+ | $0.00152 | $1.52 | $0.00004 |

Jobs filtered out by `keywords`, `location`, `remoteOnly`, or `remoteScope` are not saved or charged.

## Frequently asked questions

### How do I find a company's Greenhouse token?
Check the company's Greenhouse job board URL (`boards.greenhouse.io/{token}`). The `{token}` slug (for example `stripe`, `cloudflare`, `figma`, `airbnb`, `databricks`, `coinbase`) is what you pass in the `companies` array.

### Do I need a Greenhouse API key or login?
No. The Apify Actor queries Greenhouse's public job board JSON API (`boards-api.greenhouse.io/v1/boards/{token}/jobs`). You only need your `APIFY_TOKEN`.

### How does remote eligibility filtering work?
When `includeDescription` is `true` or `remoteScope` is set, the Actor parses each job's location and description into `remote_scope` (`worldwide`, `country:US`, `region:EMEA`, `unspecified`), `is_hybrid`, `visa_sponsorship`, and `timezone_requirement`.

### Are there ready-to-import n8n and Make.com templates?
Yes. See the companion MIT repository: [benthepythondev00/greenhouse-jobs-scraper-n8n-make-templates](https://github.com/benthepythondev00/greenhouse-jobs-scraper-n8n-make-templates).
