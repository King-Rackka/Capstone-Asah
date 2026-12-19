# Madani POS - Render Deployment Preparation

Status: DRAFT - awaiting reviewer approval, merge and team deployment confirmation
Date: 16 December 2026
Revision: 17 December 2026

## Scope

- Support H-12 and AI-11 acceptance.
- Deploy FastAPI with R3 BM25 retrieval.
- Preserve E13, sentiment model and C2-R4B guardrail.
- Preserve existing API contracts and timeout configuration.
- No retraining, threshold tuning or official evaluation rerun.
- Production deployment and online acceptance remain pending.

## Deployment configuration candidate

Repository: rachmankirin/Capstone-Asah
Branch: main

Deploy from the team repository and the main branch only
after PR #77 has been approved and merged.

Historical local validation base:
4e2373019e4ac9933dcb3cbd5f89e6e08806d1dd

The historical validation base identifies the revision used
for the original local runtime evidence. It is not the
production deployment target.

Record the actual deployed main commit during online acceptance.

Do not deploy from a personal fork or the PR branch.

| Setting | Configuration |
| --- | --- |
| Service name | madani-pos-ai |
| Runtime | Python |
| Python version | 3.11.9 |
| Region | Singapore, if available |
| Instance | Free |
| Root directory | Repository root; leave the field empty |
| Health check path | `/` |
| Auto-deploy | Off |

The service name and region are configuration candidates.
Confirm their availability during team deployment.

Build command:

    pip install -r ai-service/requirements-prod.txt

Start command:

    cd ai-service && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1

The minimal production requirements are intended for R3 BM25.

Do not enable R4C using this minimal dependency set.
R4C requires its additional dependencies and retrieval index.

## AI service environment variables

| Variable | Configuration |
| --- | --- |
| `PYTHON_VERSION` | `3.11.9` |
| `SOP_RETRIEVER_MODE` | `R3` |
| `BACKEND_URL` | Required. Backend base URL confirmed by Fawwaz, for example `https://madani-backend-madanipos.vercel.app/api/v1`. |
| `AI_SERVICE_TOKEN` | Required. Minimum 24 characters. Must exactly match `AI_SERVICE_TOKEN` in the backend environment. |
| `INTERNAL_SERVICE_TOKEN` | Required. Minimum 24 characters. Must exactly match `INTERNAL_SERVICE_TOKEN` in the backend environment. |
| `INTERNAL_REQUEST_TIMEOUT_MS` | `2000` |
| `GEMINI_API_KEY` | Required for Gemini generation. Configure securely through Render environment variables. |
| `GEMINI_MODEL` | Required for Gemini generation. Use `gemini-3.5-flash-lite`, the model used in AI-07 evaluation. |
| `GEMINI_TIMEOUT_SECONDS` | `8` |
| `OLLAMA_URL` | Optional. Configure an HTTPS origin reachable from Render for remote Ollama. Leave empty if unavailable. |
| `OLLAMA_MODEL` | Optional. Use `qwen3:4b-instruct` when Ollama is available. Otherwise leave empty. |
| `OLLAMA_AUTH_USERNAME` | Required for remote Ollama over HTTPS. Leave empty when Ollama is disabled or using unauthenticated local loopback. |
| `OLLAMA_AUTH_PASSWORD` | Required for remote Ollama over HTTPS. Leave empty when Ollama is disabled or using unauthenticated local loopback. |
| `SLM_TIMEOUT_SECONDS` | `8` |

`CHROMA_PATH` is not required for the R3 retrieval path.

### Backend base URL

`BACKEND_URL` must point to the backend origin or its
`/api/v1` base URL. The AI client normalizes the API prefix.

Do not configure a specific `/chat` or `/internal/...`
endpoint as the backend base URL.

Confirm the actual backend URL with Fawwaz before deployment.

### Gemini configuration

`GEMINI_MODEL` has no default value in the AI service
configuration and must be explicitly configured.

Use `gemini-3.5-flash-lite` to preserve the model configuration
used in AI-07 evaluation.

`GEMINI_API_KEY` is required for actual Gemini generation.

If either the key or model configuration is unavailable,
successful Gemini generation cannot be assumed.

Configure the API key only in the appropriate service
environment settings.

### Optional Ollama configuration

The Ollama model previously used in local AI testing is
`qwen3:4b-instruct`.

Only configure remote Ollama when a secure HTTPS origin is
available and reachable from Render. Both
`OLLAMA_AUTH_USERNAME` and `OLLAMA_AUTH_PASSWORD` must be
configured for HTTP Basic Authentication over HTTPS.

Keep credentials separate from `OLLAMA_URL`. Do not embed
credentials in the URL or commit them to the repository.
Configure credentials through the deployment environment.

For unauthenticated local loopback connections, leave both
authentication variables empty.

If Ollama is disabled or no secure endpoint is available,
leave `OLLAMA_URL`, `OLLAMA_MODEL`, `OLLAMA_AUTH_USERNAME`,
and `OLLAMA_AUTH_PASSWORD` empty.

For the current capstone submission, remote Ollama remains
disabled on Render. Gemini remains the primary generation
provider.

When Gemini fails and Ollama is unavailable, the existing
generation pipeline returns the static fallback.

A successful fallback response does not establish that
Gemini or Ollama generation succeeded.

Do not expose an unsecured Ollama endpoint merely to
complete deployment acceptance.

### Service token requirements

Both service tokens must contain at least 24 characters
to satisfy the backend environment validation.

- `AI_SERVICE_TOKEN` authenticates backend requests to
  the AI service.
- `INTERNAL_SERVICE_TOKEN` authenticates AI service
  requests to protected internal backend endpoints.
- Each token must exactly match its corresponding value
  in both service environments.
- Use separate secrets for the two token purposes.

Generate a random token locally:

    python -c "import secrets; print(secrets.token_urlsafe(32))"

Run this command separately for each token when provisioning
new credentials.

Coordinate token provisioning or rotation with Fawwaz.

Do not replace existing shared tokens without coordination,
because mismatched values may interrupt service communication.

An empty `AI_SERVICE_TOKEN` is not valid and causes
authentication unavailability with HTTP 503.

An empty `INTERNAL_SERVICE_TOKEN` disables chat runtime
initialization.

Empty tokens must never be treated as valid credentials.

No actual credentials belong in this document, repository,
frontend, screenshots, logs or PR descriptions.

Store credentials only in the appropriate service environment
settings and exchange them through an agreed secure channel.

## Backend coordination

Fawwaz configures the backend environment in Vercel after
the actual Render service URL becomes available.

| Backend variable | Configuration |
| --- | --- |
| `AI_SERVICE_URL` | Required. Actual Render service origin, for example `https://madani-pos-ai.onrender.com`, without `/api/v1` or a trailing slash. |
| `AI_SERVICE_TOKEN` | Minimum 24 characters. Exactly matches the corresponding AI service token. |
| `INTERNAL_SERVICE_TOKEN` | Minimum 24 characters. Exactly matches the corresponding AI service token. |
| `AI_REQUEST_TIMEOUT_MS` | `25000` |

The Render URL above is an example, not a confirmed
live deployment address.

The backend adds the required AI endpoint paths itself,
including `/chat`, `/predict-intent`, `/analyze-sentiment`
and `/health`.

After updating backend environment variables, redeploy
the backend project on Vercel and verify service connectivity.

Preserve the existing C1 timeout configuration:

| Timeout | Value |
| --- | --- |
| Gemini generation | 8 seconds |
| Ollama generation | 8 seconds |
| Existing SOP generation budget | Unchanged |
| AI internal backend request | 2000 ms |
| Backend AI request | 25000 ms |

The AI service reads stock and sales through internal
backend endpoints, not directly through Supabase.

### Backend troubleshooting

Verify `BACKEND_URL`, backend reachability and matching
service tokens before diagnosing chatbot routing failures.

The C2-R4B guardrail requires access to the backend product
catalogue.

If the required catalogue cannot be retrieved, chat requests
may return HTTP 503 `CHAT_UNAVAILABLE`, including
out-of-scope and complaint questions.

Stock and sales requests may also return HTTP 503
`BACKEND_UNAVAILABLE` when their required operational
data cannot be retrieved.

These are existing fail-closed and backend-unavailability
behaviours.

They are not evidence that the classifier or guardrail
requires retraining.

Do not bypass the guardrail or fabricate operational data
to make an unavailable-backend test pass.

## Render Free tier and cold start

As noted during PR #77 review, a Free instance can spin
down after approximately 15 minutes without traffic.

The first request after spin-down may take substantially
longer than a request to an already-running service.

The backend currently waits up to 25000 ms for an AI
request. An actual Render cold start may exceed this timeout.

Before a scheduled demo or warm end-to-end acceptance test:

1. Open the actual Render service root URL using `GET /`.
2. Wait until the root endpoint returns HTTP 200.
3. Verify authenticated `/health` using the configured token.
4. Inspect provider status and verify backend connectivity.
5. Continue with website chatbot acceptance testing.

Use `/` as the Render health check path.

The `/health` endpoint requires Bearer authentication
under C6 and must not be made public for hosting checks.

A successful root health check confirms basic service
availability, not complete provider or backend readiness.

Measure an actual cold request separately before performing
the warm-up procedure.

Record:

- Actual deployed commit.
- Cold-start response time.
- Warm-request response time.
- HTTP status and response outcome.
- Test conditions.
- Provider availability.
- Actual hosted memory consumption.

The historical Windows startup measurement of 18.385 seconds
must not be reported as actual Render cold-start latency.

The proposed 10-second response target remains subject to
actual online measurement.

## Local validation evidence

The following results were obtained using the historical
local validation base documented above.

- Fresh minimal installation: PASS.
- Twelve direct dependency pins match requirements.txt.
- Dependency integrity: PASS.
- FastAPI startup: 18.385 seconds.
- Endpoint smoke tests: 8/8 PASS.
- Peak Windows working set: 183.3 MiB.
- R3 initialization: PASS.
- Guardrail threshold: 0.39.
- Heavy module isolation: PASS.
- Lifecycle cleanup: PASS.

Full regression in the historical review environment:
1543/1543 PASS.

### Independent macOS review

During PR #77 review, Rachman reported:

- Fresh minimal environment installation succeeded.
- Dependency integrity check passed.
- Virtual environment size was approximately 370 MB.
- First startup was approximately 18 seconds.
- Second startup was approximately 2 seconds.
- Memory consumption was approximately 196 MB.
- Public root endpoint returned HTTP 200.
- Authenticated health endpoint behaved according to C6.
- Intent classification and sentiment endpoints worked.
- R3 chatbot fallback worked without a Gemini key.
- Backend-unavailability handling worked.

These are reviewer-reported local observations.

Neither the Windows nor macOS results establish actual
Render performance, Linux build success or production
end-to-end acceptance.

## Remaining validation

- Build and startup on Render using the approved team main commit.
- Record the actual deployed commit and service origin.
- Measure actual hosted memory consumption.
- Verify public root health check.
- Verify authenticated health check and Gemini status.
- Verify actual Gemini generation.
- Verify Ollama reachability and failover if configured.
- Verify static fallback when no usable generation provider exists.
- Verify grounded SOP answers against the source document.
- Verify backend base URL and matching service authentication.
- Verify product catalogue access required by the guardrail.
- Verify backend integration with the demo database.
- Verify website chatbot acceptance.
- Verify deployed AI-13 clarification behaviour.
- Verify chat history persistence.
- Measure actual Render cold-start latency separately.
- Measure warm online response latency.
- Validate response correctness as well as response speed.
- Compare online measurements with the applicable response targets.

Do not report an unavailable provider test as passed merely
because the static fallback path works.

Record unavailable dependencies, blocked scenarios and
unexecuted tests explicitly.

The proposed 10-second response target has not yet been
verified on the hosted service.

Do not rerun official model evaluation or blind datasets
as part of deployment acceptance.

## Team coordination

| Team member | Responsibility |
| --- | --- |
| Ulya | Deployment and actual provider validation. |
| Meiza | Deployment preparation and AI-11 acceptance. |
| Fawwaz | Backend configuration, service tokens and backend integration. |
| Raditya | Website chatbot acceptance and chat history. |
| Ketua | Approval and merge coordination. |

AI-11 website acceptance is coordinated by Meiza and Raditya,
with technical assistance from Ulya and Fawwaz when required.

Deployment must not begin before reviewer approval,
merge into team main and team deployment confirmation.
