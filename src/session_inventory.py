"""Property-management session inventory with small typed domain models."""

from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any, Generic, TypeVar
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


T = TypeVar("T")


@dataclass(frozen=True)
class Envelope(Generic[T]):
    ok: bool
    data: T | None
    error: dict[str, Any] | None
    metadata: dict[str, Any] | None


@dataclass(frozen=True)
class MaintenanceRequest:
    request_id: str
    property_id: str
    description: str
    status: str = "open"


@dataclass(frozen=True)
class TenantDocument:
    document_id: str
    tenant_id: str
    kind: str
    expires_on: date


@dataclass(frozen=True)
class InspectionReminder:
    reminder_id: str
    property_id: str
    due_on: date
    note: str


@dataclass(frozen=True)
class SessionSummary:
    session_id: str
    current: bool
    label: str


class InfraiError(RuntimeError):
    """An envelope-level response that the property service can report."""

    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Envelope[Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        attempts = 0
        while True:
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read()
                    break
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status != 429 or attempts >= 3:
                    break
                retry_after = error.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempts
                time.sleep(delay)
                attempts += 1
            except URLError as error:
                raise RuntimeError(f"transport error: {error.reason}") from error
        envelope = json.loads(raw.decode("utf-8"))
        if not envelope.get("ok"):
            detail = envelope.get("error") or {"message": "request rejected"}
            raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
        return Envelope(True, envelope.get("data"), None, envelope.get("metadata"))

    def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        # Canonical capability used by this example: auth.session.list_for_user
        result = self._request("GET", f"/v1/auth/session/list_for_user/{user_id}")
        return result.data if isinstance(result.data, list) else []

    def revoke_session(self, session_id: str) -> None:
        self._request("POST", f"/v1/auth/session/revoke/{session_id}", {"session_id": session_id})


def inventory_and_sign_out_others(client: InfraiClient, user_id: str, current_session_id: str) -> list[SessionSummary]:
    """Return the inventory after applying the user's sign-out decision."""
    sessions = client.list_sessions(user_id)
    summaries: list[SessionSummary] = []
    for session in sessions:
        session_id = str(session["session_id"])
        is_current = session_id == current_session_id
        if not is_current:
            client.revoke_session(session_id)
        summaries.append(SessionSummary(session_id, is_current, "current" if is_current else "revoked"))
    return summaries


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory a property manager's active sessions")
    parser.add_argument("user_id")
    parser.add_argument("current_session_id")
    args = parser.parse_args()
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        parser.error("INFRAI_API_KEY is required")
    client = InfraiClient(api_key)
    try:
        result = inventory_and_sign_out_others(client, args.user_id, args.current_session_id)
    except InfraiError as error:
        print(json.dumps({"ok": False, "error": error.detail}, indent=2))
        return 1
    print(json.dumps([asdict(item) for item in result], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
