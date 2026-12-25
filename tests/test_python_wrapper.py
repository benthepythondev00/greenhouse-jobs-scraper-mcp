import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "python"))

import greenhouse_jobs_mcp as mcp  # noqa: E402

SAMPLE_PATH = REPO_ROOT / "examples" / "live-sample-jobs.json"


class TestGreenhousePythonMCP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_rows = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def test_live_sample_is_valid(self) -> None:
        self.assertEqual(len(self.sample_rows), 3)
        ids = {r["job_id"] for r in self.sample_rows}
        self.assertEqual(ids, {"8144196", "8239006", "8311069"})

    def test_rpc_initialize_and_tools_list(self) -> None:
        init = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "greenhouse-jobs-scraper-mcp")

        tools = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = [t["name"] for t in tools["result"]["tools"]]
        self.assertEqual(
            names,
            [
                "search_greenhouse_jobs",
                "find_remote_eligible_jobs",
                "monitor_company_departments",
                "summarize_greenhouse_hiring",
            ],
        )

    def test_normalize_and_tool_calls(self) -> None:
        payload, charge = mcp.normalize_actor_input(
            {"companies": ["Stripe", "figma"], "keywords": ["engineer"], "maxResults": 5, "maxTotalChargeUsd": 2.0}
        )
        self.assertEqual(payload["companies"], ["stripe", "figma"])
        self.assertEqual(payload["maxResults"], 5)
        self.assertEqual(charge, 2.0)

        with self.assertRaises(ValueError):
            mcp.normalize_actor_input({"companies": []})

        resp = mcp.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "summarize_greenhouse_hiring",
                    "arguments": {"companies": ["stripe"], "maxResults": 3},
                },
            },
            caller=lambda p, max_total_charge_usd=None: self.sample_rows,
        )
        structured = resp["result"]["structuredContent"]
        self.assertEqual(structured["totalJobs"], 3)
        self.assertEqual(structured["companyCounts"]["Stripe"], 3)
        self.assertEqual(structured["newestRole"]["job_id"], "8311069")

    def test_manifests_and_configs_parse(self) -> None:
        server = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(server["name"], "io.github.benthepythondev00/greenhouse-jobs-scraper")
        self.assertEqual(server["websiteUrl"], "https://apify.com/benthepythondev/greenhouse-jobs-scraper")

        glama = json.loads((REPO_ROOT / "glama.json").read_text(encoding="utf-8"))
        self.assertIn("benthepythondev00", glama["maintainers"])

        schema = json.loads((REPO_ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertEqual(schema["@graph"][0]["@type"], "SoftwareSourceCode")

        for cfg in (
            "configs/claude-desktop.json",
            "configs/cursor.mcp.json",
            "configs/vscode.mcp.json",
            "configs/windsurf.mcp.json",
            "configs/chatgpt-responses-api.json",
        ):
            json.loads((REPO_ROOT / cfg).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
