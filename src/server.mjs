#!/usr/bin/env node
/**
 * Zero-dependency MIT-licensed MCP stdio server for:
 * Greenhouse Jobs Scraper - Tech Hiring Data on Apify.
 *
 * Actor URL: https://apify.com/benthepythondev/greenhouse-jobs-scraper
 * Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper
 * Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~greenhouse-jobs-scraper/run-sync-get-dataset-items
 */

import readline from "node:readline";
import { fileURLToPath } from "node:url";

export const SERVER_NAME = "greenhouse-jobs-scraper-mcp";
export const SERVER_VERSION = "1.0.0";
export const PROTOCOL_VERSION = "2025-06-18";
export const ACTOR_SLUG = "benthepythondev~greenhouse-jobs-scraper";
export const ACTOR_URL = "https://apify.com/benthepythondev/greenhouse-jobs-scraper";
export const HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper";
export const APIFY_SYNC_URL = `https://api.apify.com/v2/acts/${ACTOR_SLUG}/run-sync-get-dataset-items`;

export const MAX_COMPANIES = 50;
export const MAX_KEYWORDS = 50;
export const MAX_RESULTS = 5000;
const TOKEN_RE = /^[a-z0-9][a-z0-9_-]{0,99}$/i;

const TOOL_ANNOTATIONS = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: true,
};

const SHARED_SEARCH_PROPERTIES = {
  companies: {
    type: "array",
    items: { type: "string" },
    minItems: 1,
    maxItems: MAX_COMPANIES,
    default: ["stripe"],
    description:
      "Up to 50 Greenhouse company board tokens (slug from boards.greenhouse.io/{token}, e.g. 'stripe', 'cloudflare', 'figma', 'airbnb').",
  },
  keywords: {
    type: "array",
    items: { type: "string" },
    maxItems: MAX_KEYWORDS,
    description:
      "Optional job title keywords to filter by (e.g. ['engineer', 'devops', 'product']). Leave empty for all open roles.",
  },
  location: {
    type: "string",
    description:
      "Optional location substring filter (e.g. 'remote', 'San Francisco', 'New York', 'London').",
  },
  remoteOnly: {
    type: "boolean",
    default: false,
    description: "Only return remote job positions (default false).",
  },
  maxResults: {
    type: "integer",
    minimum: 1,
    maximum: MAX_RESULTS,
    default: 20,
    description: "Maximum number of matching jobs to return (1 to 5000, default 20).",
  },
  includeDescription: {
    type: "boolean",
    default: false,
    description:
      "Include full plain-text job descriptions plus remote_scope, is_hybrid, visa_sponsorship, and timezone_requirement.",
  },
  remoteScope: {
    type: "string",
    description:
      "Optional remote eligibility filter: 'worldwide', 'unspecified', 'country', 'region', or a specific code such as 'country:US' or 'region:EMEA'.",
  },
  maxTotalChargeUsd: {
    type: "number",
    minimum: 0.01,
    maximum: 100,
    description: "Optional Apify spend cap in USD for this run.",
  },
};

export const TOOLS = [
  {
    name: "search_greenhouse_jobs",
    description:
      "Search open jobs across 1 to 50 Greenhouse ATS company boards without login or API keys via benthepythondev/greenhouse-jobs-scraper on Apify.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: SHARED_SEARCH_PROPERTIES,
      additionalProperties: false,
    },
  },
  {
    name: "find_remote_eligible_jobs",
    description:
      "Fetch Greenhouse jobs with full descriptions enabled and filter by real remote eligibility (remote_scope, is_hybrid, visa_sponsorship, timezone_requirement).",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: {
        ...SHARED_SEARCH_PROPERTIES,
        excludeHybrid: {
          type: "boolean",
          default: false,
          description: "Exclude roles flagged as hybrid (is_hybrid === true).",
        },
        requireVisaSponsorship: {
          type: "boolean",
          default: false,
          description: "Keep only roles where visa_sponsorship is 'yes'.",
        },
      },
      additionalProperties: false,
    },
  },
  {
    name: "monitor_company_departments",
    description:
      "Monitor open headcount across target Greenhouse company tokens grouped by company and department, sorted newest first by posted_date.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: SHARED_SEARCH_PROPERTIES,
      additionalProperties: false,
    },
  },
  {
    name: "summarize_greenhouse_hiring",
    description:
      "Summarize a Greenhouse hiring snapshot: company counts, top departments, top locations, remote vs hybrid share, remote_scope breakdown, visa_sponsorship breakdown, employment_type breakdown, and newest open role.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: SHARED_SEARCH_PROPERTIES,
      additionalProperties: false,
    },
  },
];

function isInt(value) {
  return typeof value === "number" && Number.isInteger(value);
}

export function normalizeActorInput(args = {}, { forceIncludeDescription = false } = {}) {
  const payload = {};

  const rawCompanies = args.companies === undefined ? ["stripe"] : args.companies;
  if (!Array.isArray(rawCompanies) || rawCompanies.length === 0) {
    throw new Error("companies must be a non-empty array of Greenhouse company tokens");
  }
  if (rawCompanies.length > MAX_COMPANIES) {
    throw new Error(`companies supports at most ${MAX_COMPANIES} tokens per call`);
  }
  const companies = [];
  for (const item of rawCompanies) {
    if (typeof item !== "string" || !TOKEN_RE.test(item.trim())) {
      throw new Error(`Invalid Greenhouse company token: ${item}`);
    }
    companies.push(item.trim().toLowerCase());
  }
  payload.companies = [...new Set(companies)];

  if (args.keywords !== undefined) {
    if (!Array.isArray(args.keywords) || args.keywords.length > MAX_KEYWORDS) {
      throw new Error(`keywords must be an array of at most ${MAX_KEYWORDS} strings`);
    }
    const keywords = [];
    for (const kw of args.keywords) {
      if (typeof kw !== "string" || !kw.trim()) {
        throw new Error("Every keywords entry must be a non-empty string");
      }
      keywords.push(kw.trim());
    }
    if (keywords.length > 0) {
      payload.keywords = keywords;
    }
  }

  if (args.location !== undefined) {
    if (typeof args.location !== "string") {
      throw new Error("location must be a string");
    }
    if (args.location.trim()) {
      payload.location = args.location.trim();
    }
  }

  payload.remoteOnly = Boolean(args.remoteOnly);

  if (args.maxResults !== undefined) {
    if (!isInt(args.maxResults) || args.maxResults < 1 || args.maxResults > MAX_RESULTS) {
      throw new Error(`maxResults must be an integer between 1 and ${MAX_RESULTS}`);
    }
    payload.maxResults = args.maxResults;
  } else {
    payload.maxResults = 20;
  }

  payload.includeDescription = forceIncludeDescription ? true : Boolean(args.includeDescription);

  if (args.remoteScope !== undefined) {
    if (typeof args.remoteScope !== "string") {
      throw new Error("remoteScope must be a string");
    }
    if (args.remoteScope.trim()) {
      payload.remoteScope = args.remoteScope.trim();
    }
  }

  let maxTotalChargeUsd = null;
  if (args.maxTotalChargeUsd !== undefined) {
    if (typeof args.maxTotalChargeUsd !== "number" || args.maxTotalChargeUsd < 0.01 || args.maxTotalChargeUsd > 100) {
      throw new Error("maxTotalChargeUsd must be a number between 0.01 and 100");
    }
    maxTotalChargeUsd = args.maxTotalChargeUsd;
  }

  return { payload, maxTotalChargeUsd };
}

export function filterRemoteEligibleJobs(rows, opts = {}) {
  const excludeHybrid = Boolean(opts.excludeHybrid);
  const requireVisaSponsorship = Boolean(opts.requireVisaSponsorship);

  const jobs = (Array.isArray(rows) ? rows : []).filter((r) => r && r.job_id);
  const matched = jobs.filter((row) => {
    if (excludeHybrid && row.is_hybrid === true) return false;
    if (requireVisaSponsorship && row.visa_sponsorship !== "yes") return false;
    return true;
  });

  matched.sort((a, b) => String(b.posted_date || "").localeCompare(String(a.posted_date || "")));

  return {
    actorUrl: ACTOR_URL,
    totalScanned: jobs.length,
    matchedJobs: matched.length,
    filters: {
      excludeHybrid,
      requireVisaSponsorship,
      remoteScope: opts.remoteScope || null,
    },
    jobs: matched.map((row) => ({
      job_id: row.job_id,
      job_title: (row.job_title || "").trim(),
      company_name: row.company_name || "",
      company_token: row.company_token || "",
      location: row.location || "",
      remote_flag: Boolean(row.remote_flag),
      remote_scope: row.remote_scope || "unspecified",
      is_hybrid: Boolean(row.is_hybrid),
      visa_sponsorship: row.visa_sponsorship || "unspecified",
      timezone_requirement: row.timezone_requirement ?? null,
      employment_type: row.employment_type ?? null,
      departments: Array.isArray(row.departments) ? row.departments : [],
      posted_date: row.posted_date || null,
      job_url: row.job_url || "",
    })),
  };
}

export function groupCompanyDepartments(rows) {
  const jobs = (Array.isArray(rows) ? rows : []).filter((r) => r && r.job_id);
  const companiesMap = new Map();

  for (const row of jobs) {
    const token = row.company_token || "unknown";
    if (!companiesMap.has(token)) {
      companiesMap.set(token, {
        company_token: token,
        company_name: row.company_name || token,
        total_openings: 0,
        remote_openings: 0,
        departments: {},
        newest_posted_date: null,
        roles: [],
      });
    }
    const entry = companiesMap.get(token);
    entry.total_openings += 1;
    if (row.remote_flag === true) entry.remote_openings += 1;

    const depts = Array.isArray(row.departments) && row.departments.length > 0 ? row.departments : ["Unspecified"];
    for (const d of depts) {
      entry.departments[d] = (entry.departments[d] || 0) + 1;
    }

    if (row.posted_date && (!entry.newest_posted_date || row.posted_date > entry.newest_posted_date)) {
      entry.newest_posted_date = row.posted_date;
    }

    entry.roles.push({
      job_id: row.job_id,
      job_title: (row.job_title || "").trim(),
      departments: depts,
      location: row.location || "",
      remote_flag: Boolean(row.remote_flag),
      employment_type: row.employment_type ?? null,
      posted_date: row.posted_date || null,
      job_url: row.job_url || "",
    });
  }

  const companies = [...companiesMap.values()]
    .map((c) => {
      c.roles.sort((a, b) => String(b.posted_date || "").localeCompare(String(a.posted_date || "")));
      return c;
    })
    .sort((a, b) => b.total_openings - a.total_openings || a.company_token.localeCompare(b.company_token));

  return {
    actorUrl: ACTOR_URL,
    totalJobs: jobs.length,
    companiesTracked: companies.length,
    companies,
  };
}

export function summarizeGreenhouseHiring(rows) {
  const jobs = (Array.isArray(rows) ? rows : []).filter((r) => r && r.job_id);
  const companyCounts = {};
  const departmentCounts = {};
  const locationCounts = {};
  const remoteScopeCounts = {};
  const visaCounts = {};
  const employmentTypeCounts = {};
  let remoteCount = 0;
  let hybridCount = 0;
  let newestRole = null;

  for (const row of jobs) {
    const company = row.company_name || row.company_token || "Unknown";
    companyCounts[company] = (companyCounts[company] || 0) + 1;

    const depts = Array.isArray(row.departments) && row.departments.length > 0 ? row.departments : ["Unspecified"];
    for (const d of depts) {
      if (typeof d === "string" && d.trim()) {
        departmentCounts[d.trim()] = (departmentCounts[d.trim()] || 0) + 1;
      }
    }

    const loc = (row.location || "Unknown").trim();
    locationCounts[loc] = (locationCounts[loc] || 0) + 1;

    if (row.remote_flag === true) remoteCount += 1;
    if (row.is_hybrid === true) hybridCount += 1;

    if (row.remote_scope !== undefined) {
      const rs = row.remote_scope || "unspecified";
      remoteScopeCounts[rs] = (remoteScopeCounts[rs] || 0) + 1;
    }
    if (row.visa_sponsorship !== undefined) {
      const vs = row.visa_sponsorship || "unspecified";
      visaCounts[vs] = (visaCounts[vs] || 0) + 1;
    }

    const et = row.employment_type || "unspecified";
    employmentTypeCounts[et] = (employmentTypeCounts[et] || 0) + 1;

    if (row.posted_date && (!newestRole || row.posted_date > newestRole.posted_date)) {
      newestRole = {
        job_id: row.job_id,
        job_title: (row.job_title || "").trim(),
        company_name: company,
        location: loc,
        posted_date: row.posted_date,
        job_url: row.job_url || "",
      };
    }
  }

  const topEntries = (obj, limit = 10) =>
    Object.entries(obj)
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .slice(0, limit)
      .map(([name, count]) => ({ name, count }));

  return {
    actorUrl: ACTOR_URL,
    totalJobs: jobs.length,
    remoteCount,
    remoteShare: jobs.length ? Math.round((remoteCount / jobs.length) * 1000) / 1000 : 0,
    hybridCount,
    companyCounts,
    topDepartments: topEntries(departmentCounts, 10),
    topLocations: topEntries(locationCounts, 10),
    remoteScopeCounts,
    visaSponsorshipCounts: visaCounts,
    employmentTypeCounts,
    newestRole,
  };
}

export async function callApifyActor(payload, { maxTotalChargeUsd = null, token = null, fetchImpl = fetch } = {}) {
  const apiToken = (token || process.env.APIFY_TOKEN || "").trim();
  if (!apiToken) {
    throw new Error(
      "Missing APIFY_TOKEN environment variable. Create one at https://console.apify.com/settings/integrations"
    );
  }
  const params = new URLSearchParams({ clean: "true", format: "json" });
  if (maxTotalChargeUsd !== null) {
    params.set("maxTotalChargeUsd", String(maxTotalChargeUsd));
  }
  const url = `${APIFY_SYNC_URL}?${params.toString()}`;
  const resp = await fetchImpl(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiToken}`,
      "Content-Type": "application/json",
      "User-Agent": `${SERVER_NAME}/${SERVER_VERSION}`,
    },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const body = await resp.text();
    throw new Error(`Apify API error HTTP ${resp.status}: ${body.slice(0, 400)}`);
  }
  const items = await resp.json();
  return Array.isArray(items) ? items : [];
}

export async function handleToolCall(toolName, toolArgs = {}, deps = {}) {
  const caller = deps.callApifyActor || callApifyActor;

  if (toolName === "search_greenhouse_jobs") {
    const { payload, maxTotalChargeUsd } = normalizeActorInput(toolArgs);
    const items = await caller(payload, { maxTotalChargeUsd });
    const jobs = items.filter((r) => r && r.job_id);
    return {
      actorUrl: ACTOR_URL,
      companiesRequested: payload.companies.length,
      totalJobs: jobs.length,
      jobs,
    };
  }

  if (toolName === "find_remote_eligible_jobs") {
    const { payload, maxTotalChargeUsd } = normalizeActorInput(toolArgs, { forceIncludeDescription: true });
    const items = await caller(payload, { maxTotalChargeUsd });
    return filterRemoteEligibleJobs(items, {
      excludeHybrid: toolArgs.excludeHybrid,
      requireVisaSponsorship: toolArgs.requireVisaSponsorship,
      remoteScope: payload.remoteScope,
    });
  }

  if (toolName === "monitor_company_departments") {
    const { payload, maxTotalChargeUsd } = normalizeActorInput(toolArgs);
    const items = await caller(payload, { maxTotalChargeUsd });
    return groupCompanyDepartments(items);
  }

  if (toolName === "summarize_greenhouse_hiring") {
    const { payload, maxTotalChargeUsd } = normalizeActorInput(toolArgs);
    const items = await caller(payload, { maxTotalChargeUsd });
    return summarizeGreenhouseHiring(items);
  }

  throw new Error(`Unknown tool: ${toolName}`);
}

export async function handleRpcMessage(message, deps = {}) {
  if (!message || typeof message !== "object") {
    return {
      jsonrpc: "2.0",
      id: null,
      error: { code: -32600, message: "Invalid Request" },
    };
  }
  const { id, method, params } = message;

  if (method === "notifications/initialized" || method === "notifications/cancelled") {
    return null;
  }

  if (method === "initialize") {
    return {
      jsonrpc: "2.0",
      id,
      result: {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: {} },
        serverInfo: {
          name: SERVER_NAME,
          version: SERVER_VERSION,
        },
      },
    };
  }

  if (method === "ping") {
    return { jsonrpc: "2.0", id, result: {} };
  }

  if (method === "tools/list") {
    return {
      jsonrpc: "2.0",
      id,
      result: { tools: TOOLS },
    };
  }

  if (method === "tools/call") {
    const toolName = params?.name;
    const toolArgs = params?.arguments || {};
    try {
      const output = await handleToolCall(toolName, toolArgs, deps);
      return {
        jsonrpc: "2.0",
        id,
        result: {
          content: [
            {
              type: "text",
              text: JSON.stringify(output, null, 2),
            },
          ],
          structuredContent: output,
        },
      };
    } catch (err) {
      return {
        jsonrpc: "2.0",
        id,
        result: {
          isError: true,
          content: [
            {
              type: "text",
              text: String(err?.message || err),
            },
          ],
        },
      };
    }
  }

  if (id === undefined || id === null) return null;
  return {
    jsonrpc: "2.0",
    id,
    error: {
      code: -32601,
      message: `Method not found: ${method}`,
    },
  };
}

function startStdioServer() {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(
        JSON.stringify({
          jsonrpc: "2.0",
          id: null,
          error: { code: -32700, message: "Parse error" },
        }) + "\n"
      );
      return;
    }
    const response = await handleRpcMessage(parsed);
    if (response) {
      process.stdout.write(JSON.stringify(response) + "\n");
    }
  });
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  startStdioServer();
}
