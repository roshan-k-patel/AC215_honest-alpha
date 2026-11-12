"""Client for the test interface: the harness's only route to a statistic. It holds an HTTP
client and nothing else; the harness container mounts no data."""

from __future__ import annotations

import time
from urllib.parse import quote


class InterfaceError(RuntimeError):
    """The test interface could not be reached or failed. The run stops closed."""


class TestInterfaceClient:
    __test__ = False   # not a pytest class

    def __init__(self, http):
        self.http = http          # httpx.Client with base_url set (a FastAPI TestClient in the tests)

    @classmethod
    def from_url(cls, url: str, timeout: float = 120.0) -> "TestInterfaceClient":
        import httpx

        return cls(httpx.Client(base_url=url.rstrip("/"), timeout=timeout))

    def wait_ready(self, seconds: float = 30.0) -> None:
        deadline = time.time() + seconds
        last = None
        while time.time() < deadline:
            try:
                if self.http.get("/health").status_code == 200:
                    return
            except Exception as e:  # noqa: BLE001
                last = e
            time.sleep(1.0)
        raise InterfaceError(f"test interface not ready after {seconds:.0f}s: {last}")

    def settings(self) -> dict:
        """The interface's version and the settings behind its bar and its counts. A run records them;
        a service that does not report them is refused, since the run could not say what bar it faced."""
        try:
            body = self.http.get("/health").json()
        except Exception as e:  # noqa: BLE001
            raise InterfaceError(f"GET /health failed: {type(e).__name__}: {e}") from None
        if not isinstance(body, dict) or not isinstance(body.get("settings"), dict):
            raise InterfaceError("the test interface does not report its settings")
        return {"version": body.get("version"), **body["settings"]}

    def has_case(self, case_id: str) -> bool:
        try:
            cases = self.http.get("/cases").json()
        except Exception as e:  # noqa: BLE001
            raise InterfaceError(f"GET /cases failed: {type(e).__name__}: {e}") from None
        return any(c.get("case_id") == case_id for c in cases)

    def post_test(self, spec: dict) -> tuple[int, dict]:
        """(200, result) for a counted or repeated test, (422, {status: rejected, errors}) for a
        refused request. Anything else raises: no statistic exists without a log row."""
        try:
            r = self.http.post("/tests", json=spec)
            body = r.json()
        except Exception as e:  # noqa: BLE001
            raise InterfaceError(f"POST /tests failed: {type(e).__name__}: {e}") from None
        if r.status_code not in (200, 422) or not isinstance(body, dict):
            raise InterfaceError(f"POST /tests returned {r.status_code}: {str(body)[:300]}")
        return r.status_code, body

    def family(self, family_id: str) -> dict:
        try:
            r = self.http.get("/families/" + quote(family_id, safe="|:"))
            return r.json()
        except Exception as e:  # noqa: BLE001
            raise InterfaceError(f"GET /families failed: {type(e).__name__}: {e}") from None
