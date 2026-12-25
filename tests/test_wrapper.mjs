import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  TOOLS,
  normalizeActorInput,
  filterRemoteEligibleJobs,
  groupCompanyDepartments,
  summarizeGreenhouseHiring,
  handleRpcMessage,
} from "../src/server.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SAMPLE_ROWS = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "examples", "live-sample-jobs.json"), "utf8")
);

test("initialize and tools/list expose 4 Greenhouse MCP tools", async () => {
  const init = await handleRpcMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
  assert.equal(init.result.serverInfo.name, "greenhouse-jobs-scraper-mcp");

  const list = await handleRpcMessage({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
  assert.equal(list.result.tools.length, 4);
  assert.deepEqual(
    list.result.tools.map((t) => t.name),
    [
      "search_greenhouse_jobs",
      "find_remote_eligible_jobs",
      "monitor_company_departments",
      "summarize_greenhouse_hiring",
    ]
  );
  for (const tool of TOOLS) {
    assert.equal(tool.annotations.readOnlyHint, true);
    assert.equal(tool.annotations.destructiveHint, false);
  }
});

test("normalizeActorInput validates tokens and bounds", () => {
  const { payload, maxTotalChargeUsd } = normalizeActorInput({
    companies: ["Stripe", "cloudflare", "stripe"],
    keywords: ["engineer"],
    maxResults: 15,
    remoteOnly: true,
    includeDescription: true,
    remoteScope: "country:US",
    maxTotalChargeUsd: 1.5,
  });
  assert.deepEqual(payload.companies, ["stripe", "cloudflare"]);
  assert.deepEqual(payload.keywords, ["engineer"]);
  assert.equal(payload.maxResults, 15);
  assert.equal(payload.remoteOnly, true);
  assert.equal(payload.includeDescription, true);
  assert.equal(payload.remoteScope, "country:US");
  assert.equal(maxTotalChargeUsd, 1.5);

  assert.throws(() => normalizeActorInput({ companies: [] }), /non-empty array/);
  assert.throws(() => normalizeActorInput({ companies: ["bad token!"] }), /Invalid Greenhouse company token/);
  assert.throws(() => normalizeActorInput({ maxResults: 99999 }), /between 1 and 5000/);
});

test("filterRemoteEligibleJobs, groupCompanyDepartments, and summarizeGreenhouseHiring work on live sample", () => {
  const filtered = filterRemoteEligibleJobs(SAMPLE_ROWS, { excludeHybrid: true });
  assert.equal(filtered.totalScanned, 3);
  assert.equal(filtered.matchedJobs, 3);
  assert.equal(filtered.jobs[0].job_id, "8311069");

  const grouped = groupCompanyDepartments(SAMPLE_ROWS);
  assert.equal(grouped.totalJobs, 3);
  assert.equal(grouped.companiesTracked, 1);
  assert.equal(grouped.companies[0].company_token, "stripe");
  assert.equal(grouped.companies[0].total_openings, 3);

  const summary = summarizeGreenhouseHiring(SAMPLE_ROWS);
  assert.equal(summary.totalJobs, 3);
  assert.equal(summary.companyCounts.Stripe, 3);
  assert.equal(summary.remoteScopeCounts["country:US"], 1);
  assert.equal(summary.remoteScopeCounts["country:TW"], 1);
  assert.equal(summary.newestRole.job_id, "8311069");
});

test("tools/call dispatches through mocked Apify caller", async () => {
  let seenPayload = null;
  const mockCaller = async (payload) => {
    seenPayload = payload;
    return SAMPLE_ROWS;
  };
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "find_remote_eligible_jobs",
        arguments: { companies: ["stripe"], keywords: ["engineer"], maxResults: 3 },
      },
    },
    { callApifyActor: mockCaller }
  );
  assert.equal(resp.result.isError, undefined);
  assert.equal(seenPayload.includeDescription, true);
  assert.equal(resp.result.structuredContent.matchedJobs, 3);
});
