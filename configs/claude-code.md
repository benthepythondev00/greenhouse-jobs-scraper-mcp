# Claude Code MCP Setup

## Option 1: Local MIT stdio wrapper (Node.js)

```bash
claude mcp add greenhouse-jobs-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- node "/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/src/server.mjs"
```

## Option 2: Local MIT stdio wrapper (Python)

```bash
claude mcp add greenhouse-jobs-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- python3 "/ABSOLUTE/PATH/TO/greenhouse-jobs-scraper-mcp/python/greenhouse_jobs_mcp.py"
```

## Option 3: Hosted Apify MCP (Streamable HTTP, no local clone)

```bash
claude mcp add --transport http greenhouse-jobs-scraper \
  "https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper" \
  --header "Authorization: Bearer YOUR_APIFY_TOKEN"
```

Get your token at [Apify Console Integrations](https://console.apify.com/settings/integrations).
