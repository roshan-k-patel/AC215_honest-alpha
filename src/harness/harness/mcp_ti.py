"""Synchronous pipeline adapter over the standard MCP client.

The seven stages and counted-test contract are unchanged. Each call uses a short
MCP session; the server is stateless and the PostgreSQL ledger owns all state.
No automatic retry: a lost response can follow a committed statistical look.
"""
from __future__ import annotations

import anyio
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from .ti import InterfaceError


class MCPTestInterfaceClient:
    transport_name = "mcp"

    def __init__(self, endpoint, run_id, case_id, token=None):
        self.endpoint, self.run_id, self.case_id = endpoint, run_id, case_id
        self._token = token
        self.tools = {}

    async def _request(self, name=None, arguments=None):
        import httpx

        if isinstance(self.endpoint, str):
            async with httpx.AsyncClient(timeout=120, headers=(
                {"Authorization": "Bearer " + self._token} if self._token else {})) as http:
                async with Client(streamable_http_client(self.endpoint, http_client=http)) as client:
                    return await self._operation(client, name, arguments)
        async with Client(self.endpoint) as client:  # in-process protocol tests, same SDK
            return await self._operation(client, name, arguments)

    async def _operation(self, client, name, arguments):
        if name is None:
            return {t.name: t.input_schema for t in (await client.list_tools()).tools}
        return await client.call_tool(name, arguments or {})

    def wait_ready(self, seconds=30):
        # Fail closed rather than silently falling back to REST.
        try:
            self.tools = anyio.run(self._request)
        except Exception as error:
            raise InterfaceError(f"MCP discovery failed ({type(error).__name__})") from None
        required = {"run_test", "list_datasets", "get_test_count", "get_interface_settings"}
        if not required <= self.tools.keys():
            raise InterfaceError("MCP service lacks required counted-test tools")

    def _call(self, name, args=None, allow_rejected=False):
        try:
            result = anyio.run(self._request, name, args)
        except Exception as error:
            raise InterfaceError(f"MCP {name} failed ({type(error).__name__}); no automatic replay") from None
        body = result.structured_content
        if not isinstance(body, dict):
            raise InterfaceError(f"MCP {name} returned no structured result")
        if result.is_error and not (allow_rejected and body.get("status") == "rejected"):
            raise InterfaceError(f"MCP {name} failed; no statistic accepted")
        return body

    def settings(self):
        if not self.tools:
            self.wait_ready()
        return {**self._call("get_interface_settings"), "transport": "mcp",
                "tools": sorted(self.tools)}

    def has_case(self, case_id):
        return case_id == self.case_id and any(
            row.get("case_id") == case_id for row in self._call("list_datasets")["datasets"])

    def post_test(self, spec):
        if spec.get("run_id") != self.run_id or spec.get("case_id") != self.case_id:
            raise InterfaceError("MCP adapter refuses a different run or dataset")
        body = self._call("run_test", spec, allow_rejected=True)
        return (422 if body.get("status") == "rejected" else 200), body

    def family(self, family_id):
        body = self._call("get_test_count", {"run_id": self.run_id, "case_id": self.case_id})
        if body.get("family_id") != family_id:
            raise InterfaceError("MCP returned another counting family")
        return body
