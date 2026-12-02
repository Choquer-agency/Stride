# Stride agent MCP

The Stride backend serves a Streamable HTTP MCP endpoint at `https://stridecoach.app/mcp` and `/mcp/`. Both forms accept requests directly without redirects. It supports OAuth authorization code sign-in with S256 PKCE and the existing shared bearer token. Access covers all athletes and tools. The endpoint returns 503 until `STRIDE_AGENT_TOKEN` is set. OAuth clients and grants are persisted in the `agent_oauth_records` database table, created automatically by the existing startup schema initialization.

## Set up in Railway

1. Generate a long random secret locally, for example with `openssl rand -hex 32`.
2. In the Railway service for `stridecoach.app`, add `STRIDE_AGENT_TOKEN` with that value and redeploy after this PR is merged. Do not put the value in the repository or a client-side app.
3. In Grok Bot's remote MCP settings, set the server URL to `https://stridecoach.app/mcp/` and send `Authorization: Bearer <STRIDE_AGENT_TOKEN>` on every request. Either URL form works. For OAuth clients, connect to the same URL, complete browser sign-in, and enter the existing agent token only on the Stride operator approval page. Approval grants read and write access to every athlete; athlete account sign-in is not used here.
4. Call `list_athletes`, then use an athlete's email as `athlete_email`. Omitting it selects Bryce.

The same tools remain available to the local stdio client through `scripts/stride_coach_mcp.py`.

## Tools

| Tool | Purpose |
| --- | --- |
| `list_athletes` | Athlete emails and plan/run overview |
| `get_coaching_context` | Profile, plan metadata, onboarding answers, check-ins, recent volume |
| `get_active_plan` | Full active plan text |
| `replace_in_plan` | Replace one exact snippet in the active plan |
| `update_plan` | Replace the entire active plan |
| `list_runs` | Run summaries with date filters and limit |
| `get_run` | Run details, splits, shoe, notes, matched workout, and HR samples |
| `hr_at` | Nearest HR sample at elapsed seconds or mm:ss |
| `elevation_at` | Nearest recorded elevation at elapsed seconds or mm:ss |
| `log_run` | Add a manually reported run |
| `update_run` | Correct an existing run |
| `list_garmin_workouts` | Garmin activity summaries |
| `get_garmin_workout` | Splits, elevation, HR zones, training effect, VO2max, weather |
| `list_weekly_checkins` | Weekly questions and answers |
| `list_wellness` | Subjective wellness history |
| `list_garmin_daily_metrics` | Sleep, HRV, resting HR, body battery, stress |
| `list_garmin_periodic_metrics` | VO2max trend, training load, race predictors |
| `list_plan_history` | Plan versions and change notes, with optional full content |
| `list_plan_adjustments` | Existing adjustment history |

List tools cap results. `get_run` includes elevation gain and loss, a route summary, treadmill samples, and stored metrics. It returns at most 200 evenly spaced HR and elevation samples by default; request `full_fidelity=true` for every stored sample, up to the 50000 sample safety limit. `list_plan_history` omits full plan text by default; set `include_content=true` to retrieve it.

## Run data and athlete webhooks

The backend migration in `app/migrations/20261115_run_metrics_webhooks.sql` runs automatically at app startup. It adds nullable run metrics and webhook settings columns, so existing rows and older app versions continue to work. Do not run the SQL against production manually. Release the updated iOS app after the backend deploy. It sends route points, elevation gain and loss, elevation profile, treadmill speed and incline, splits with HR and elevation, cadence, power, weather, and full HR samples when recorded. It also backfills rich data from runs already on the phone.

Configure a separate HTTPS webhook and key for each athlete. From an environment with access to the Stride database, run:

```bash
export STRIDE_RUN_WEBHOOK_KEY='the-athletes-private-key'
python scripts/configure_run_webhook.py athlete@example.com --url https://coach.example.com/stride/runs --key-env STRIDE_RUN_WEBHOOK_KEY
unset STRIDE_RUN_WEBHOOK_KEY
```

The script looks up the athlete by email, validates the URL, and prompts for a key if `--key-env` is omitted. The default header is `Authorization: Bearer <key>`. To use another header, add `--header X-Coach-Key`; the value still uses the `Bearer <key>` format. To disable delivery for one athlete, run `python scripts/configure_run_webhook.py athlete@example.com --clear`. The key is stored on the user's row and is never included in API or MCP responses. Keep the environment variable and terminal history private. The script requires database access, so run it in an authorized admin environment; it is not an athlete-facing API.

Every new or changed run from phone sync, Garmin, Fitbit, or the agent's run tools queues a `run.completed` or `run.updated` event after its database transaction commits. The background sender loads that run and its own athlete together, then posts only to that athlete's configured URL. It retries failed deliveries three times with a short timeout. A matching run payload is sent at most once within ten minutes. The webhook JSON contains the run and athlete identifiers, completion time, source, distance, duration, pace, HR, elevation, matched workout, and a `data` object with splits, treadmill samples, elevation profile, and HR samples. HR samples are reduced to about one every five seconds for delivery, and the outgoing body is capped at about 500 KB. The full samples and route remain in the database. Webhook failures are logged without the key and do not fail a run save.

To rotate one athlete's webhook key, run the same command with a new key and update that athlete's coach receiver. To stop deliveries, use `--clear`.

Plan edits update the active `training_plans` row with `source='server_edit'`, a required `change_note`, and a fresh `updated_at`. On the next plan sync, the phone shows "Your coach updated your plan" and the athlete taps Apply. Keep `WEEK 1`, consecutive week headers at the start of lines, and day lines such as `- Monday: Easy Run - Total: 8 km`. Invalid plan text is rejected before saving. A full plan replacement must include every week. Plan history contains the stored generation, edit, and backfill versions; these agent edits update the current active row in place, as the local MCP already does.

## Rotate the token

Generate a new random value, replace `STRIDE_AGENT_TOKEN` in Railway, and redeploy. Update Grok Bot's bearer token to the new value. The old token and existing OAuth access/refresh tokens stop working as soon as the new deployment is active. Pending consent and authorization codes also become invalid. Registered clients remain in the database; complete OAuth approval again after rotation. To disable the endpoint, remove the variable and redeploy; all MCP requests then return 503.


## OAuth troubleshooting and production verification

Issue #17 reported intermittent DCR HTTP 404 failures from Nov 28 through Dec 1, 2026. The repository implementation had only a shared bearer-token gate: it had no discovery, registration, authorize, or token routes, and its 401 challenge was just `Bearer`. OAuth clients therefore could not register. The original mount also redirected authenticated `/mcp` requests to `/mcp/`. The local history shows MCP added in `5189df6` on Nov 14 and run-data changes in `605feb9` later that day; there are no MCP route changes around Nov 27-28. Missing OAuth support is the most likely cause of the reported 404. The temporary recovery cannot be attributed to a specific deploy without Railway logs or client configuration history. There was no in-memory OAuth registry in this implementation to lose on restart.

Discovery now advertises the exact public endpoints `/register`, `/authorize`, and `/token` on `https://stridecoach.app`. The origin is fixed to the production HTTPS origin rather than derived from proxy headers or internal hosts. Root and `/mcp` path-suffixed well-known discovery URLs, including trailing slashes, are supported. `/register/`, `/authorize/`, `/token/` and their `/mcp`-prefixed aliases route directly. Unknown `/mcp/...` and `/oauth/...` paths return a descriptive 400. The OpenID configuration aliases supply OAuth metadata for discovery compatibility; Stride does not issue OpenID ID tokens.

A Railway backend deploy is required. Startup creates the new table automatically in the existing database; no manual SQL migration or new environment variable is required. Keep the existing `DATABASE_URL` and `STRIDE_AGENT_TOKEN` stable across redeploys. Registration records survive worker restarts and redeploys. Access tokens last one hour; refresh tokens last 30 days and rotate on use. Authorization codes expire after five minutes and can be exchanged only once. Consent expires after ten minutes. Token rotation invalidates grants without removing registered clients.

After deployment, run this checklist without supplying or printing any secrets:

```bash
# All variants must return 200 and public HTTPS URLs, never an internal host.
for name in oauth-protected-resource oauth-authorization-server openid-configuration; do
  for suffix in '' '/' '/mcp' '/mcp/'; do
    curl --fail-with-body -sS "https://stridecoach.app/.well-known/${name}${suffix}"
    printf '\n'
  done
done

# Both must return 401 with no Location redirect and a WWW-Authenticate header
# containing https://stridecoach.app/.well-known/oauth-protected-resource/mcp.
for path in /mcp /mcp/; do
  curl -sS -D - -o /dev/null -X POST "https://stridecoach.app${path}"
done

# Register at the registration_endpoint advertised above. Expect 201 + client_id.
# Public clients receive no client_secret. Use your actual callback for real sign-in.
curl --fail-with-body -sS https://stridecoach.app/register \
  -H 'Content-Type: application/json' \
  --data '{"client_name":"Stride production check","redirect_uris":["http://127.0.0.1:8765/callback"],"token_endpoint_auth_method":"none","grant_types":["authorization_code","refresh_token"],"response_types":["code"]}'

# Malformed authorization/token requests should be clear 400/401 errors, not 404.
curl -sS -D - https://stridecoach.app/authorize
curl -sS -D - -X POST https://stridecoach.app/token
```

Then reconnect the coach using its OAuth browser flow, approve on the Stride page, and verify `get_active_plan`, `get_run`, and `replace_in_plan` load (exercise writes only with an intended edit). Repeat discovery and sign-in using the same registered client after a Railway restart to verify production database persistence. If DCR still returns 404, compare the client's requested URL with `registration_endpoint`, confirm the deployed commit and domain routing in Railway, and check request status logs without logging authorization headers, consent forms, codes, or token responses. A 503 indicates the agent token is not configured; a token `invalid_client` indicates missing or mismatched registration credentials. Reapprove after deliberate agent-token rotation.
