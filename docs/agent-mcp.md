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

List tools cap results. `get_run` includes elevation gain and loss, a route summary, treadmill samples, and stored metrics. It returns at most 200 evenly spaced points per stream by default, including GPS, with complete segments and step summaries. Set `max_hr_samples` (2-5000) to change that per-stream limit, or request `full_fidelity=true` for every stored sample. Optional `streams` selects metric keys, for example `["hr_samples", "pace_samples", "treadmill.distance_samples"]`; `"treadmill"` includes all treadmill streams. `stream_sample_counts` reports original counts. The legacy top-level HR and route fields remain available. `list_plan_history` omits full plan text by default; set `include_content=true` to retrieve it.

## Run data and athlete webhooks

The backend migration in `app/migrations/20261115_run_metrics_webhooks.sql` runs automatically at app startup. It adds nullable run metrics and webhook settings columns, so existing rows and older app versions continue to work. Do not run the SQL against production manually. Release the updated iOS app after the backend deploy. It sends route points, elevation gain and loss, elevation profile, treadmill speed and incline, splits with HR and elevation, cadence, power, weather, and full HR samples when recorded. It also backfills rich data from runs already on the phone.

### Capture-to-coach audit and fidelity update

Audit of commit `605feb9` and the code before this update:

| Stage | Previously carried | Gap and change |
| --- | --- | --- |
| FTMS parser and Bluetooth provider | Speed, console distance, incline, pace, HR, energy, elevation gain, console clock and other FTMS fields; provider rebases console distance to workout distance | View model retained only speed and incline histories plus HR. Now retain each parsed numeric FTMS field independently, including the console odometer and console pace. |
| Outdoor provider and run view model | GPS coordinates, filtered altitude, speed, distance, HR, km splits; interval engine had planned phases only in memory | Now record distance and app pace streams, accept optional provider cadence/power, and snapshot planned targets and observed phase transitions. Progression workouts and single-step planned runs also get segments. |
| Result, recovery checkpoint and SwiftData history | Route, HR, speed and incline histories; optional cadence/power/weather storage slots | New optional `capturedMetricsJSON` survives the result, recovery checkpoint, permanent run save and server pull. |
| Sync payload | `metrics_json` with route, elevation, treadmill speed/incline, enriched splits and context; HR separately in `hr_samples_json` | Outdoor speed was omitted. Now upload outdoor speed, captured fields, segments and HR inside metrics too. A versioned backfill retries data still present on the phone. |
| API, model and database | Pydantic accepted an arbitrary metrics dictionary; `Run.metrics_json` stored JSONB; `GET /api/runs` returned it | Explicit null/empty metrics on retries could erase history. Now omit empty optional metric values and merge partial updates, including nested treadmill fields. `GET /api/runs/{run_id}` returns full metrics for the authenticated owner. |
| MCP `get_run` | Converted a missing/null metrics column into `{}`; separate HR and km splits; GPS only with full fidelity; only HR/elevation bounded by default | Now expose available legacy HR/splits through metrics, all streams with independent sampling, segments and readable `step_summary`. |
| Run webhook | Run summary, matched workout, capped stream arrays, route summary | Now include segments, `step_summary` and `data.full_streams` fetch instructions with run ID, owner-authenticated API path and MCP arguments. All treadmill arrays participate in the size cap. |

The historical Dec 2 AssaultRunner failure cannot be attributed to a specific app build or request without its upload and stored row. In this checkout, the typed treadmill metrics builder already emits a treadmill object, and the backend accepts that field; a missing/null column explains MCP's `{}` projection. The verified gaps were missing capture/persistence for console distance and interval boundaries, omitted outdoor speed, and destructive empty/partial retries. This update fixes those paths and projects available legacy data. It cannot recreate readings or planned-step boundaries that were never recorded. A Swift wire-format regression also found that the shared arbitrary-JSON encoder converted numeric 0/1 into booleans; it now preserves JSON number types.

### Stored metric contract

`metrics_json` is additive JSONB, with `schema_version: 2` on new phone captures. Unknown provider fields remain intact. Existing speed/incline formats remain compatible:

| Key | Sample shape and units |
| --- | --- |
| `speed_samples` and `treadmill.speed_samples` | `{t, kmh}`, speed in km/h |
| `pace_samples` | `{t, value}`, app's live pace in seconds/km; independent of console pace |
| `distance_pace_samples` | `{t, value}`, pace derived from the distance/time smoother in seconds/km |
| `distance_samples` | `{t, value}`, validated workout-relative distance in meters |
| `hr_samples` | `{t, bpm}`, selected BLE monitor or FTMS HR; also retained in `hr_samples_json` |
| `route_points` | `{latitude, longitude, altitude, timestamp, speed}`, degrees, meters, elapsed seconds, m/s |
| `elevation_profile` | `{t, elevation_m}`, filtered GPS altitude in meters |
| `cadence_samples`, `power_samples` | `{t, value}`, steps/min and watts when a provider supplies them |
| `treadmill.reported_speed_samples`, `reported_average_speed_samples` | `{t, value}`, unmodified console km/h |
| `treadmill.reported_pace_samples`, `reported_average_pace_samples` | `{t, value}`, unmodified console seconds/km; do not assume AssaultRunner console pace is reliable |
| `treadmill.distance_samples` | `{t, value}`, unmodified console odometer meters, including reset behavior |
| `treadmill.incline_samples` | `{t, percent}`, existing incline format |
| `treadmill.reported_incline_samples` | `{t, value}`, unmodified console incline percent |
| Other `treadmill.*_samples` | `{t, value}` for ramp angle (degrees), positive/negative elevation gain (meters), total energy (kcal), energy/hour (kcal/h), energy/minute (kcal/min), HR (bpm), metabolic equivalent (MET), elapsed and remaining console time (seconds) |

`t` and route `timestamp` are elapsed active-run seconds; pauses are excluded. Numeric histories are capped independently to about one sample/second, so partial FTMS packets do not suppress another field. GPS retains provider route points. Missing sensors produce missing streams, not invented values. Current GPS/FTMS providers do not supply cadence or running power; the unified sample now accepts those optional fields for sources that do. Existing imported cadence and power still round-trip.

`segments` has one entry per parsed planned step (zero-based `step_index`, type `warmup`, `rep`, `recovery`, `cooldown`; a simple planned workout uses `run`). `planned` contains `distance_m` or `duration_s`, pace description, and numeric `pace_min_sec_per_km`/`pace_max_sec_per_km` where available. Observed `start_time_s`, `end_time_s`, `start_distance_m` and `end_distance_m` are recorded at engine transitions. Sampling or delayed callbacks can move observed boundaries beyond the prescribed target; no boundary is guessed retrospectively from the plan. `status` is `completed`, `partial` or `not_started`; unstarted steps have no actual boundaries. If workout text cannot be parsed, the app keeps its existing warning and records the overall planned run rather than inventing rep boundaries.

Each observed segment gets `actual` duration, distance, average pace (elapsed time/distance), average speed (distance/elapsed time), average/max HR and average incline. Average HR/incline are time-weighted; a reading expires after ten seconds so gaps are not carried indefinitely. Missing measurements remain null. `deviation` contains actual minus planned distance/duration, plus signed seconds/km outside the pace range (negative is faster, positive slower, zero within range). `step_summary` repeats the compact index/type/status/planned/actual/deviation fields for direct coach review. Free and legacy runs use recorded km splits plus a final partial lap; these are explicitly type `lap`, never inferred workout reps.

No new PostgreSQL migration is required: this uses the existing nullable JSONB column installed by the startup migration above. New optional SwiftData history storage uses automatic migration. The iOS app must be rebuilt and released for new capture to take effect. Backend deployment alone adds read projections, retry protection and webhook summaries for data already available. Backfill uploads only data actually retained on the phone.

Regression checks: `.venv/bin/python -m pytest -q` exercises upload schema, serialized SQL insert values, API/MCP output, summaries, sampling, retry SQL and webhook bounds using stubbed database I/O (the existing webhook-test pattern). It is not a live PostgreSQL integration test. `python3 StrideApp/Tests/check_run_metrics.py` compiles actual capture, model fields, sync builder and JSON encoder without the Xcode-only SwiftData macro; `check_workout_adjustments.py` exercises observed planned-step transitions. Full device/Xcode validation is still needed for BLE hardware and SwiftData migration.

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


### Verification on December 14, 2026

At main commit `9187320`, the 14 focused agent MCP/OAuth tests passed, including three subtests. Live checks against `https://stridecoach.app` confirmed:

- All 12 documented well-known discovery variants returned HTTP 200, advertising the public HTTPS authorization, registration and token endpoints.
- Unauthenticated POST requests to both `/mcp` and `/mcp/` returned HTTP 401 with the correct resource-metadata challenge and no redirect.
- Dynamic client registration at `/register` returned HTTP 201 and a client ID. The reported registration HTTP 404 was not reproduced.

Issue #17 remains pending an authenticated Grok reconnection and real tool calls. This verification session had no agent credential, and Railway CLI authentication was unavailable. No production restart, token rotation, authenticated write, or plan edit was performed. Local OAuth tests cover database-backed registration persistence and the authorization flow; they do not establish that Grok's existing authorization works. Reconnect Grok through its OAuth flow and verify `get_active_plan` and `get_run`; exercise `replace_in_plan` only for an intended plan edit.

Issue #16's production Swift state-machine regression passed for 20/45-second escalation, speed adjustments, on-target recovery, dismissal, segment changes, warm-up/cool-down/recovery exclusions, missing data, noise and settings. The engine, overlay and settings files are included in the checked-in Xcode application target, with modifiers on indoor and outdoor run views. Hardware verification requires installing the current main build.
