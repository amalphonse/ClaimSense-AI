# Milestone 4: access control and the audit trail

*Status 2026-12-21: built, tested and recorded against the running stack. Not yet deployed to AWS.*

## How to run and check

```bash
docker compose up --build            # access service on :8001, viewer on :8000 (localhost only)
python3 scripts/two_user_test.py     # records docs/m4/two-user-test.md against the running service
.venv/bin/python -m pytest -q        # includes tests/test_access.py (the boundary) and the viewer tests
```

## The boundary

`access/service.py` is the only component that reads claim data. The viewer (`app/`) and the agents never import
the data module, and a test checks that. On every call the service does these in order, and stops at the first
refusal: **verify the token, check the role, check entitlement, write the audit record, then read data.**

| Role | Can | Cannot |
|---|---|---|
| `adjuster` | list, view and run the co-pilot on their **own assigned** claims | see anyone else's claim |
| `qa_reviewer` | list and view **any** claim, read-only, with names and VINs masked | run a decision, confirm, read the audit trail |
| `auditor` | read the **audit trail** | see any claim contents |
| `executive`, `service` | nothing yet (default deny) | everything |

Refusals do not say why: "not yours", "does not exist" and "role not permitted" all return the same 403 body. The
real reason goes to the audit trail only. Requests without a valid token get 401.

## Evidence checklist

| Deliverable | Evidence |
|---|---|
| 1. Data access boundary deployed and callable | `access/service.py`; own container in `docker-compose.yml`; `GET /healthz` on `127.0.0.1:8001`. **Not yet on AWS** (needs the account and ECR). |
| 2. Authorisation on every route; no valid token is refused | `tests/test_access.py`: no token, garbage, expired, forged signature, wrong audience, unsigned (`alg: none`), unknown user. Only `/healthz`, the dev login and the dev user list are open, and none returns claim data. |
| 3. Access control in code, before any agent | `access/authz.py`; `tests/test_access.py::test_authorisation_runs_before_any_data_is_read`; `tests/test_pipeline.py::test_refusal_runs_no_agent_and_is_audited` |
| 4. Two-user test recorded | CI re-runs it on every push (artifact `two-user-test`). [`two-user-test.md`](two-user-test.md): alice and bob request the same claim, both requests and both responses, plus a no-token request and the audit lines they left |
| 5. Audit record for every call, granted or denied | `access/audit.py`; test that each call writes exactly one record with user, role, action, resource, result and reason; test that no claim contents are ever recorded |

## Known limits (be honest about these)

- **The sign-in is a development stand-in.** The development login issues a token to any listed user with no
  password. Anyone who can reach port 8001 can sign in as any user. It must stay on localhost until Cognito (or
  another identity provider) issues the tokens. Turn it off with `CLAIMSENSE_DEV_LOGIN=0`.
- **One image, two services.** The viewer container still contains the data files; the code does not read them,
  but a stronger separation would ship the viewer without them.
- **The audit trail is a local file** (`logs/audit.jsonl`), not tamper-evident and not yet in CloudWatch.
- **The offline evaluation harness reads the data module directly** (it calls the same authorisation function and
  audits the same way). It is an internal tool, not a route.
- **No MCP server.** The agents have no tools (ADR-011), so an MCP server would serve only our own code. It can
  wrap the same routes later.
- **The SIU lead role** needs stored decisions to define "referred claims", which do not exist yet.
- The `docker compose` model comes from `CLAIMSENSE_MODEL`; an old value in `.env` overrides the default.

## Still to do
- Deploy the service to AWS and show the CloudWatch audit records (needs the account, ECR and the identity provider).
- Replace the development token issuer; log an ADR when the choice is made.
