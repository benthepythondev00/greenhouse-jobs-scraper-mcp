# Example Prompts for Greenhouse Jobs Scraper MCP

Copy and paste these prompts into Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, or ChatGPT once the MCP server is connected.

## 1. Search engineering roles at specific tech companies
> Use `search_greenhouse_jobs` with `companies: ["stripe", "cloudflare", "figma"]`, `keywords: ["engineer"]`, and `maxResults: 15`. Return a table with job_title, company_name, departments, location, remote_flag, posted_date, and job_url.

## 2. Find remote jobs open to a specific country or region
> Call `find_remote_eligible_jobs` for `companies: ["cloudflare", "gitlab", "vercel", "datadog"]`, `keywords: ["engineer"]`, `remoteScope: "country:US"`, `excludeHybrid: true`, and `maxResults: 25`. Show title, company, remote_scope, visa_sponsorship, timezone_requirement, and apply URL.

## 3. Track hiring by department for recruiting or B2B outreach
> Run `monitor_company_departments` on `companies: ["stripe", "databricks", "coinbase"]` with `maxResults: 30`. Group open roles by company and department so we can see which teams are hiring fastest.

## 4. Summarize hiring signals across a watchlist
> Call `summarize_greenhouse_hiring` for `companies: ["airbnb", "notion", "linear", "sentry"]` with `includeDescription: true` and `maxResults: 40`. Summarize remote vs hybrid share, top departments, visa sponsorship availability, and the newest open roles.
