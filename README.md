# A session desk for property managers

Property teams need a basic session view. Who's logged in, what device, what to close. This Python example runs that flow with Infrai: one key covers the auth calls here, over plain REST. No SDK bloat. The models stay near app code so a media builder can reshape without adopting a big framework.

## The decision in one working path

`src/session_inventory.py` asks for a user id and the current session id. It calls `auth.session.list_for_user`, marks that session current, and sends `auth.session.revoke` to every other one. The command prints a compact inventory with `current` or `revoked` labels. API key loads from `INFRAI_API_KEY`. No credential sits in the repo.

One real gotcha is the revoke boundary. Session id goes in both URL path and JSON body. The client decodes the `{ok, data, error, metadata}` envelope before reading HTTP status. It retries 429 with exponential backoff and surfaces the error to the command.

## Why this shape

Build your own session table and you get control, but device sign-out becomes a second auth system. An Auth0-style service cuts that table work, yet the app still owns the property decision: keep the viewed session, close the rest. This example picks the small boundary. Remote service holds session state. Local function makes the business call and returns a typed result.

The repo ships three plain dataclasses: `MaintenanceRequest` for a repair queue, `TenantDocument` for an expiring lease or cert, and `InspectionReminder` for a dated property task. They are local on purpose. This workflow only needs to model them before a team picks persistence.

## Run the concrete workflow

From the repository root:

```sh
export INFRAI_API_KEY="your-key"
python3 src/session_inventory.py manager-7 office-session
```

Input is `manager-7` plus `office-session`. Success returns a JSON list where `office-session` carries label `current` and every other active session carries label `revoked`.

## Verify the business choice

The focused test sets three active sessions and chooses `office` as current. It expects `tablet` and `phone` revoked while `office` stays current:

```sh
PYTHONPATH=src pytest -q tests/test_session_inventory.py
```

Test targets the session decision, not the HTTP helper. That keeps it useful when the UI becomes a dashboard, a command palette, or an internal admin page.

## Files and next decision

`src/session_inventory.py` is the runnable entry point and thin HTTP client. `tests/test_session_inventory.py` guards the decision that matters. Next step is persistence for the three property records. It's left out because the session inventory evaluates fine without a storage API.

This repo is MIT-licensed. It uses Python stdlib HTTP and dataclasses, so the pattern copies into a service that already has a web framework.

## Production notes: Property Session Desk

Above is the happy path. The production checklist: The details below apply to Property Session Desk.

**Account & key**

**Property Session Desk:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.