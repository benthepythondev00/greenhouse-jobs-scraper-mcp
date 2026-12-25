#!/usr/bin/env python3
"""Zero-dependency MIT-licensed Python MCP stdio server for Greenhouse Jobs Scraper on Apify.

Actor URL: https://apify.com/benthepythondev/greenhouse-jobs-scraper
Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper
Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~greenhouse-jobs-scraper/run-sync-get-dataset-items
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

SERVER_NAME = "greenhouse-jobs-scraper-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
ACTOR_SLUG = "benthepythondev~greenhouse-jobs-scraper"
ACTOR_URL = "https://apify.com/benthepythondev/greenhouse-jobs-scraper"
HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/greenhouse-jobs-scraper"
APIFY_SYNC_URL = f"https://api.apify.com/v2/acts/{ACTOR_SLUG}/run-sync-get-dataset-items"

MAX_COMPANIES = 50
MAX_KEYWORDS = 50
MAX_RESULTS = 5000
TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,99}$", re.IGNORECASE)

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}

SHARED_SEARCH_PROPERTIES: dict[str, Any] = {
    "companies": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": MAX_COMPANIES,
        "default": ["stripe"],
        "description": "Up to 50 Greenhouse company board tokens (e.g. 'stripe', 'cloudflare', 'figma').",
    },
    "keywords": {
        "type": "array",
        "items": {"type": "string"},
        "maxItems": MAX_KEYWORDS,
        "description": "Optional job title keywords to filter by.",
    },
    "location": {
        "type": "string",
        "description": "Optional location substring filter (e.g. 'remote', 'San Francisco').",
    },
    "remoteOnly": {
        "type": "boolean",
        "default": False,
        "description": "Only return remote job positions (default false).",
    },
    "maxResults": {
        "type": "integer",
        "minimum": 1,
        "maximum": MAX_RESULTS,
        "default": 20,
        "description": "Maximum number of matching jobs to return (1 to 5000, default 20).",
    },
    "includeDescription": {
        "type": "boolean",
        "default": False,
        "description": "Include full descriptions plus remote_scope, is_hybrid, visa_sponsorship, and timezone_requirement.",
    },
    "remoteScope": {
        "type": "string",
        "description": "Optional remote eligibility filter: 'worldwide', 'unspecified', 'country', 'region', or e.g. 'country:US'.",
    },
    "maxTotalChargeUsd": {
        "type": "number",
        "minimum": 0.01,
        "maximum": 100,
        "description": "Optional Apify spend cap in USD for this run.",
    },
}

TOOLS = [
    {
        "name": "search_greenhouse_jobs",
        "description": "Search open jobs across 1 to 50 Greenhouse ATS company boards without login via benthepythondev/greenhouse-jobs-scraper on Apify.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": SHARED_SEARCH_PROPERTIES,
            "additionalProperties": False,
        },
    },
    {
        "name": "find_remote_eligible_jobs",
        "description": "Fetch Greenhouse jobs with descriptions enabled and filter by remote eligibility (remote_scope, is_hybrid, visa_sponsorship).",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                **SHARED_SEARCH_PROPERTIES,
                "excludeHybrid": {
                    "type": "boolean",
                    "default": False,
                    "description": "Exclude roles flagged as hybrid (is_hybrid == true).",
                },
                "requireVisaSponsorship": {
                    "type": "boolean",
                    "default": False,
                    "description": "Keep only roles where visa_sponsorship is 'yes'.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "monitor_company_departments",
        "description": "Monitor open headcount across target Greenhouse company tokens grouped by company and department, sorted newest first.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": SHARED_SEARCH_PROPERTIES,
            "additionalProperties": False,
        },
    },
    {
        "name": "summarize_greenhouse_hiring",
        "description": "Summarize a Greenhouse hiring snapshot: company counts, top departments, locations, remote vs hybrid share, remote_scope, visa_sponsorship, and newest role.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": SHARED_SEARCH_PROPERTIES,
            "additionalProperties": False,
        },
    },
]


def normalize_actor_input(
    args: dict[str, Any] | None = None,
    *,
    force_include_description: bool = False,
) -> tuple[dict[str, Any], float | None]:
    args = args or {}
    payload: dict[str, Any] = {}

    raw_companies = args.get("companies", ["stripe"])
    if not isinstance(raw_companies, list) or not raw_companies:
        raise ValueError("companies must be a non-empty array of Greenhouse company tokens")
    if len(raw_companies) > MAX_COMPANIES:
        raise ValueError(f"companies supports at most {MAX_COMPANIES} tokens per call")
    seen: set[str] = set()
    cleaned_companies: list[str] = []
    for item in raw_companies:
        if not isinstance(item, str) or not TOKEN_RE.match(item.strip()):
            raise ValueError(f"Invalid Greenhouse company token: {item}")
        tok = item.strip().lower()
        if tok not in seen:
            seen.add(tok)
            cleaned_companies.append(tok)
    payload["companies"] = cleaned_companies

    if "keywords" in args and args["keywords"] is not None:
        raw_kw = args["keywords"]
        if not isinstance(raw_kw, list) or len(raw_kw) > MAX_KEYWORDS:
            raise ValueError(f"keywords must be an array of at most {MAX_KEYWORDS} strings")
        cleaned_kw: list[str] = []
        for kw in raw_kw:
            if not isinstance(kw, str) or not kw.strip():
                raise ValueError("Every keywords entry must be a non-empty string")
            cleaned_kw.append(kw.strip())
        if cleaned_kw:
            payload["keywords"] = cleaned_kw

    if "location" in args and args["location"] is not None:
        if not isinstance(args["location"], str):
            raise ValueError("location must be a string")
        if args["location"].strip():
            payload["location"] = args["location"].strip()

    payload["remoteOnly"] = bool(args.get("remoteOnly", False))

    if "maxResults" in args and args["maxResults"] is not None:
        mr = args["maxResults"]
        if isinstance(mr, bool) or not isinstance(mr, int) or mr < 1 or mr > MAX_RESULTS:
            raise ValueError(f"maxResults must be an integer between 1 and {MAX_RESULTS}")
        payload["maxResults"] = mr
    else:
        payload["maxResults"] = 20

    payload["includeDescription"] = True if force_include_description else bool(args.get("includeDescription", False))

    if "remoteScope" in args and args["remoteScope"] is not None:
        if not isinstance(args["remoteScope"], str):
            raise ValueError("remoteScope must be a string")
        if args["remoteScope"].strip():
            payload["remoteScope"] = args["remoteScope"].strip()

    max_charge: float | None = None
    if "maxTotalChargeUsd" in args and args["maxTotalChargeUsd"] is not None:
        mc = args["maxTotalChargeUsd"]
        if isinstance(mc, bool) or not isinstance(mc, (int, float)) or mc < 0.01 or mc > 100:
            raise ValueError("maxTotalChargeUsd must be a number between 0.01 and 100")
        max_charge = float(mc)

    return payload, max_charge


def filter_remote_eligible_jobs(
    rows: list[dict[str, Any]],
    *,
    exclude_hybrid: bool = False,
    require_visa_sponsorship: bool = False,
    remote_scope: str | None = None,
) -> dict[str, Any]:
    jobs = [r for r in (rows or []) if isinstance(r, dict) and r.get("job_id")]
    matched: list[dict[str, Any]] = []
    for row in jobs:
        if exclude_hybrid and row.get("is_hybrid") is True:
            continue
        if require_visa_sponsorship and row.get("visa_sponsorship") != "yes":
            continue
        matched.append(row)

    matched.sort(key=lambda r: str(r.get("posted_date") or ""), reverse=True)
    return {
        "actorUrl": ACTOR_URL,
        "totalScanned": len(jobs),
        "matchedJobs": len(matched),
        "filters": {
            "excludeHybrid": exclude_hybrid,
            "requireVisaSponsorship": require_visa_sponsorship,
            "remoteScope": remote_scope,
        },
        "jobs": [
            {
                "job_id": r["job_id"],
                "job_title": str(r.get("job_title") or "").strip(),
                "company_name": r.get("company_name") or "",
                "company_token": r.get("company_token") or "",
                "location": r.get("location") or "",
                "remote_flag": bool(r.get("remote_flag")),
                "remote_scope": r.get("remote_scope") or "unspecified",
                "is_hybrid": bool(r.get("is_hybrid")),
                "visa_sponsorship": r.get("visa_sponsorship") or "unspecified",
                "timezone_requirement": r.get("timezone_requirement"),
                "employment_type": r.get("employment_type"),
                "departments": r.get("departments") if isinstance(r.get("departments"), list) else [],
                "posted_date": r.get("posted_date"),
                "job_url": r.get("job_url") or "",
            }
            for r in matched
        ],
    }


def group_company_departments(rows: list[dict[str, Any]]) -> dict[str, Any]:
    jobs = [r for r in (rows or []) if isinstance(r, dict) and r.get("job_id")]
    companies_map: dict[str, dict[str, Any]] = {}
    for row in jobs:
        token = row.get("company_token") or "unknown"
        entry = companies_map.setdefault(
            token,
            {
                "company_token": token,
                "company_name": row.get("company_name") or token,
                "total_openings": 0,
                "remote_openings": 0,
                "departments": {},
                "newest_posted_date": None,
                "roles": [],
            },
        )
        entry["total_openings"] += 1
        if row.get("remote_flag") is True:
            entry["remote_openings"] += 1
        depts = row.get("departments") if isinstance(row.get("departments"), list) and row.get("departments") else ["Unspecified"]
        for d in depts:
            entry["departments"][d] = entry["departments"].get(d, 0) + 1
        posted = row.get("posted_date")
        if posted and (not entry["newest_posted_date"] or posted > entry["newest_posted_date"]):
            entry["newest_posted_date"] = posted
        entry["roles"].append(
            {
                "job_id": row["job_id"],
                "job_title": str(row.get("job_title") or "").strip(),
                "departments": depts,
                "location": row.get("location") or "",
                "remote_flag": bool(row.get("remote_flag")),
                "employment_type": row.get("employment_type"),
                "posted_date": posted,
                "job_url": row.get("job_url") or "",
            }
        )

    companies = list(companies_map.values())
    for c in companies:
        c["roles"].sort(key=lambda r: str(r.get("posted_date") or ""), reverse=True)
    companies.sort(key=lambda c: (-c["total_openings"], c["company_token"]))
    return {
        "actorUrl": ACTOR_URL,
        "totalJobs": len(jobs),
        "companiesTracked": len(companies),
        "companies": companies,
    }


def summarize_greenhouse_hiring(rows: list[dict[str, Any]]) -> dict[str, Any]:
    jobs = [r for r in (rows or []) if isinstance(r, dict) and r.get("job_id")]
    company_counts: dict[str, int] = {}
    department_counts: dict[str, int] = {}
    location_counts: dict[str, int] = {}
    remote_scope_counts: dict[str, int] = {}
    visa_counts: dict[str, int] = {}
    employment_type_counts: dict[str, int] = {}
    remote_count = 0
    hybrid_count = 0
    newest_role: dict[str, Any] | None = None

    for row in jobs:
        company = row.get("company_name") or row.get("company_token") or "Unknown"
        company_counts[company] = company_counts.get(company, 0) + 1
        depts = row.get("departments") if isinstance(row.get("departments"), list) and row.get("departments") else ["Unspecified"]
        for d in depts:
            if isinstance(d, str) and d.strip():
                key = d.strip()
                department_counts[key] = department_counts.get(key, 0) + 1
        loc = str(row.get("location") or "Unknown").strip()
        location_counts[loc] = location_counts.get(loc, 0) + 1
        if row.get("remote_flag") is True:
            remote_count += 1
        if row.get("is_hybrid") is True:
            hybrid_count += 1
        if "remote_scope" in row:
            rs = row.get("remote_scope") or "unspecified"
            remote_scope_counts[rs] = remote_scope_counts.get(rs, 0) + 1
        if "visa_sponsorship" in row:
            vs = row.get("visa_sponsorship") or "unspecified"
            visa_counts[vs] = visa_counts.get(vs, 0) + 1
        et = row.get("employment_type") or "unspecified"
        employment_type_counts[et] = employment_type_counts.get(et, 0) + 1
        posted = row.get("posted_date")
        if posted and (not newest_role or posted > newest_role["posted_date"]):
            newest_role = {
                "job_id": row["job_id"],
                "job_title": str(row.get("job_title") or "").strip(),
                "company_name": company,
                "location": loc,
                "posted_date": posted,
                "job_url": row.get("job_url") or "",
            }

    def top_entries(counts: dict[str, int], limit: int = 10) -> list[dict[str, Any]]:
        return [
            {"name": k, "count": v}
            for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
        ]

    return {
        "actorUrl": ACTOR_URL,
        "totalJobs": len(jobs),
        "remoteCount": remote_count,
        "remoteShare": round(remote_count / len(jobs), 3) if jobs else 0,
        "hybridCount": hybrid_count,
        "companyCounts": company_counts,
        "topDepartments": top_entries(department_counts),
        "topLocations": top_entries(location_counts),
        "remoteScopeCounts": remote_scope_counts,
        "visaSponsorshipCounts": visa_counts,
        "employmentTypeCounts": employment_type_counts,
        "newestRole": newest_role,
    }


def call_apify_actor(
    payload: dict[str, Any],
    *,
    max_total_charge_usd: float | None = None,
    token: str | None = None,
) -> list[dict[str, Any]]:
    api_token = (token or os.environ.get("APIFY_TOKEN") or "").strip()
    if not api_token:
        raise RuntimeError(
            "Missing APIFY_TOKEN environment variable. Create one at https://console.apify.com/settings/integrations"
        )
    params = {"clean": "true", "format": "json"}
    if max_total_charge_usd is not None:
        params["maxTotalChargeUsd"] = str(max_total_charge_usd)
    url = f"{APIFY_SYNC_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
            "User-Agent": f"{SERVER_NAME}/{SERVER_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else []
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Apify API error HTTP {exc.code}: {body[:400]}") from exc


def handle_tool_call(
    tool_name: str,
    tool_args: dict[str, Any] | None = None,
    *,
    caller: Callable[..., list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    tool_args = tool_args or {}
    call_fn = caller or call_apify_actor

    if tool_name == "search_greenhouse_jobs":
        payload, max_charge = normalize_actor_input(tool_args)
        items = call_fn(payload, max_total_charge_usd=max_charge)
        jobs = [r for r in items if isinstance(r, dict) and r.get("job_id")]
        return {
            "actorUrl": ACTOR_URL,
            "companiesRequested": len(payload["companies"]),
            "totalJobs": len(jobs),
            "jobs": jobs,
        }

    if tool_name == "find_remote_eligible_jobs":
        payload, max_charge = normalize_actor_input(tool_args, force_include_description=True)
        items = call_fn(payload, max_total_charge_usd=max_charge)
        return filter_remote_eligible_jobs(
            items,
            exclude_hybrid=bool(tool_args.get("excludeHybrid", False)),
            require_visa_sponsorship=bool(tool_args.get("requireVisaSponsorship", False)),
            remote_scope=payload.get("remoteScope"),
        )

    if tool_name == "monitor_company_departments":
        payload, max_charge = normalize_actor_input(tool_args)
        items = call_fn(payload, max_total_charge_usd=max_charge)
        return group_company_departments(items)

    if tool_name == "summarize_greenhouse_hiring":
        payload, max_charge = normalize_actor_input(tool_args)
        items = call_fn(payload, max_total_charge_usd=max_charge)
        return summarize_greenhouse_hiring(items)

    raise ValueError(f"Unknown tool: {tool_name}")


def handle_rpc_message(
    message: Any,
    *,
    caller: Callable[..., list[dict[str, Any]]] | None = None,
) -> dict[str, Any] | None:
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    msg_id = message.get("id")
    method = message.get("method")
    params = message.get("params") or {}

    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            output = handle_tool_call(params.get("name", ""), params.get("arguments") or {}, caller=caller)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(output, indent=2)}],
                    "structuredContent": output,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": str(exc)}],
                },
            }
    if msg_id is None:
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for line in sys.stdin:
        trimmed = line.strip()
        if not trimmed:
            continue
        try:
            parsed = json.loads(trimmed)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_message(parsed)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
