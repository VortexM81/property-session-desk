# A session desk for property managers

The first useful screen for a property-management team is often a short inventory: who is signed in, which device is the manager using now, and what should be closed. This Python example shows that workflow with Infrai: one key covers the authentication calls used here, through a plain REST interface. The surrounding models keep maintenance requests, tenant documents, and inspection reminders close to the application code so a content or media builder can adapt the shape without adopting a large framework.

## The decision in one working path

`src/session_inventory.py` asks for a user id and the current session id. It calls `auth.session.list_for_user`, marks the matching session as current, and sends `auth.session.revoke` for every other session. The command prints a compact inventory with `current` or `revoked` labels. The API key comes from `INFRAI_API_KEY`; there is no credential in the repository.

The one real gotcha is the revoke boundary: the session id belongs in both the URL path and the JSON body. The client also decodes the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, retries a 429 with exponential backoff, and surfaces the returned error to the command.

## Why this shape

An in-house session table gives a team direct control, but it also makes device sign-out a second system beside the rest of authentication. An Auth0-style service reduces that table work, while the application still owns the property-facing decision: preserve the session being viewed and close the rest. This example chooses the small boundary between those two options. The remote service handles session state; the local function makes the business decision and produces a typed result.

The same repository includes three plain dataclasses: `MaintenanceRequest` for a repair queue, `TenantDocument` for an expiring lease or certificate, and `InspectionReminder` for a dated property task. They are intentionally local records, because this workflow only needs to model them before a team chooses its persistence layer.

## Run the concrete workflow

From the repository root:

```sh
export INFRAI_API_KEY="your-key"
python3 src/session_inventory.py manager-7 office-session
```

The input is `manager-7` plus `office-session`. A successful response is a JSON list in which `office-session` has label `current` and every other active session has label `revoked`.

## Verify the business choice

The focused test supplies three active sessions and chooses `office` as the current one. It expects `tablet` and `phone` to be revoked while `office` remains current:

```sh
PYTHONPATH=src pytest -q tests/test_session_inventory.py
```

The test is deliberately about the session decision rather than the HTTP helper. That makes it useful when the eventual UI becomes a dashboard, a command palette, or a media team's internal admin page.

## Files and next decision

`src/session_inventory.py` is both the runnable entry point and the thin HTTP client. `tests/test_session_inventory.py` protects the decision that matters. The next architectural choice is persistence for the three property records; it is outside this example because the session inventory can be evaluated without inventing a storage API.

This repository is an MIT-licensed example. It uses ordinary Python standard-library HTTP and dataclasses, so the pattern can be copied into a service that already has its own web framework.

## Production notes: Property Session Desk

Above is the happy path. The production checklist: The details below apply to Property Session Desk.

**Account & key**

**Property Session Desk:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.
