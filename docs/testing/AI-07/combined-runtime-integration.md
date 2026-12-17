# Combined RAG and Guardrail Runtime Integration

## 1. Identification

| Field | Value |
|---|---|
| Project | Madani POS |
| PIC | Ulya Sara |
| Verification date | 16 December 2026 |
| Scope | AI-06, AI-07, AI-08 and AI-09 runtime composition |
| Branch | ai/AI-09-guardrail-integration |
| Guardrail checkpoint | 08162c5 |
| Reviewed AI-07 merge | bd51b27 |
| Integration checkpoint | 59ee762 |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Status | Local integration PASS; production E2E pending |

## 2. Objective

Integrate the reviewed AI-07 SOP RAG provider and the locked
AI-09 guardrail into the existing FastAPI application lifespan
and AI-06 chat pipeline.

Reuse the AI-08 validator-aware generation failover without
changing provider ordering or timeout configuration.

## 3. Runtime architecture

The application initializes E13, C2-R4B guardrail and the SOP
RAG provider once per application lifespan.

The chat pipeline performs intent classification, guardrail
evaluation and intent-specific routing.

| Intent | Runtime destination |
|---|---|
| cek_stok_potongan | Internal backend stock endpoint |
| cek_omzet | Internal backend sales endpoint |
| tanya_sop | SOP retrieval and grounded generation |
| keluhan | Existing complaint response |
| out_of_scope | Static rejection response |

The SOP pipeline uses R3 BM25 by default, followed by Gemini
generation and grounding validation.

Provider failure or invalid generation evidence triggers
Ollama failover. If both candidates fail, the service returns
a static fallback response.

## 4. Implementation

The composition root is app/main.py.

- Initialize GuardrailService by default.
- Initialize the SOP provider once per lifespan.
- Use the reviewed AI-08 generate_with_failover function.
- Use the existing AI-06 SopResult factory.
- Preserve explicit dependency overrides, including None.
- Skip default RAG initialization if guardrail is absent.
- Preserve application-owned state cleanup.
- Propagate unexpected initialization errors.

Reviewed retrieval, grounding, generation and guardrail
implementations remain unchanged.

## 5. Runtime configuration

| Parameter | Configuration |
|---|---|
| Classifier | E13 |
| Guardrail | C2-R4B |
| Confidence threshold | 0.39 |
| Default retriever | R3 BM25 |
| Optional retriever | R4C hybrid |
| Top-k | 3 parent sections |
| Primary provider | Gemini |
| Secondary provider | Ollama |
| Gemini baseline timeout | 8 seconds |
| Ollama baseline timeout | 8 seconds |
| SOP generation budget | 20 seconds |
| Mentor latency target | 10 seconds; not yet verified online |

R3 does not initialize the dense retriever or open a persistent
Chroma index. R4C remains explicitly selectable.

No classifier retraining, threshold tuning, retrieval tuning
or timeout changes were performed.

## 6. Test methodology

Combined HTTP tests use the actual FastAPI lifespan,
chat endpoint, E13 classifier, C2-R4B guardrail, R3 retrieval,
SOP corpus, grounding validator and failover orchestration.

External backend requests use httpx.MockTransport.
Gemini and Ollama responses are simulated.

Successful generation fixtures construct synthetic extractive
answers using actual retrieved context.

These tests verify technical composition and evidence-validation
contracts, not semantic quality of actual LLM responses.

## 7. Lifecycle regression

| Scenario | Result |
|---|---|
| Default RAG initialization | PASS |
| Factory dependencies | PASS |
| Factory once per lifespan | PASS |
| Restart initialization | PASS |
| Explicit provider override | PASS |
| Explicit None override | PASS |
| Missing guardrail handling | PASS |
| RAG startup failure cleanup | PASS |
| Runtime startup failure cleanup | PASS |
| Normal shutdown state cleanup | PASS |
| Existing guardrail lifecycle | 8/8 PASS |

Lifecycle regression: 18/18 PASS in 1.47 seconds.

Related runtime regression: 93/93 PASS in 1.93 seconds.

## 8. Combined HTTP integration

| Scenario | Expected source | Result |
|---|---|---|
| Valid SOP response and provider reuse | rag | PASS |
| Valid unavailable response | rag | PASS |
| Stock request | database | PASS |
| Sales request | database | PASS |
| Complaint request | keluhan | PASS |
| OOS request | out_of_scope | PASS |
| Gemini failure and Ollama success | rag | PASS |
| Invalid Gemini evidence and Ollama success | rag | PASS |
| Both providers fail | fallback | PASS |
| Both generated outputs invalid | fallback | PASS |

Combined HTTP regression: 10/10 PASS in 4.22 seconds.

The four simulated failover cases are included in the ten
combined tests, not additional cases.

Provider reuse was verified across three SOP requests within
one lifespan. Startup did not invoke generation.

The R3 startup path did not open the dense retrieval index.
The simulated backend client was closed on shutdown.

## 9. Full automated regression

| Metric | Result |
|---|---:|
| Collected | 1538 |
| Passed | 1538 |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Warnings | 1 |
| Pytest execution time | 18.48 seconds |
| JUnit duration | 18.24 seconds |
| New combined integration test cases | 20 |

The warning is an OpenTelemetry deprecation warning from
an installed FastAPI dependency.

Pytest execution time is not chatbot response latency.

Historical guardrail regression and independent AI-07 review
results are not added to this final regression total.

## 10. Integrity verification

| Verification | Result |
|---|---|
| Protected AI-09 files | 8/8 unchanged |
| Reviewed AI-07 and AI-08 dependencies | 12/12 unchanged |
| Implementation and test fingerprints | 4/4 match |
| E13 artifact SHA256 | MATCH |
| SOP document SHA256 | MATCH |
| Dependency integrity | PASS |
| Git whitespace verification | PASS |
| Environment restoration | PASS |
| Configuration tuning | Not performed |
| Official evaluation rerun | Not performed |

E13 SHA256:

    7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF

SOP document SHA256:

    AF949585B9494223AA29681430E2C33EDD29CD5DACAA1E255879D29F62C4752C

## 11. Official AI-09 evaluation status

| Official metric | Result |
|---|---|
| Fresh blind OOS rejection | 19/30 (63.33%) |
| Fresh blind valid false rejection | 4/30 (13.33%) |
| PRD offline OOS cases | 10/10 PASS |
| Overall agreed acceptance | FAIL (1/3 criteria met) |

C2-R4B was accepted by the chair as a baseline with limitations
on 16 December 2026.

The local combined regression does not change official
evaluation results or supersede the baseline decision.

No official evaluation was repeated.

## 12. Remaining limitations

- Actual Gemini through combined chat remains pending.
- Actual Ollama through combined chat remains pending.
- Human semantic evaluation remains pending.
- Evidence validation does not guarantee semantic correctness.
- Production backend and Supabase E2E remain pending.
- Hosting RAM and online latency remain pending.
- The 10-second deployed latency target is not yet verified.
- Multi-worker capacity and R4C resource cleanup are unverified.
- The SOP document remains a draft.
- Independent review and chair audit remain pending.

## 13. Reproduction

Run from the ai-service directory using an isolated test
environment and non-production configuration.

    python -m pytest tests/test_guardrail_runtime_startup.py tests/test_rag_runtime_startup.py -v

    python -m pytest tests/test_combined_rag_guardrail_integration.py -v

    python -m pytest tests -q

    python -m pip check

Do not substitute production credentials for test configuration.

## 14. Evidence

Local evidence retained outside Git:

- combined-full-regression-20261216-143758.xml
- combined-full-regression-20261216-143758.log

Related report:

- [AI-09 Guardrail Integration QA](../AI-09/guardrail-integration.md)

## 15. Conclusion

Local combined runtime composition and automated regression
have passed the technical integration checks.

The implementation is ready for independent review and
chair audit, subject to final repository verification.

This is not production deployment acceptance or a new
official model evaluation.

### PR #72 Review Follow-up: RAG Startup Failure Isolation

#### Revision context

- Date: 16 December 2026.
- Pull request: #72.
- Reviewed checkpoint: `937331c`.
- Base checkpoint: `f5a7406`.
- PIC: Ulya Sara.
- Reviewer finding: optional RAG startup failure prevents the
  entire AI service from starting.
- Source review confirmation: Rachman and Meiza.
- Revision status: local automated regression PASS.
- Independent re-review and approval: pending.

The revision is limited to optional RAG initialization failure
isolation, safe logging, lifecycle acceptance behavior, and
supporting regression tests.

#### Before-fix baseline

Both startup failures were reproduced on the reviewed checkpoint
before modifying the production source.

| ID | Scenario | Actual before fix |
|---|---|---|
| BF-01 | R4C missing optional dependency | Startup failed with ModuleNotFoundError |
| BF-02 | Invalid retrieval mode (`bogus`) | Startup failed with ValueError |

Both failures prevented FastAPI lifespan from completing.
Lifecycle state cleanup succeeded, and no backend requests or
generation calls were made.

The R4C failure was simulated by raising `ModuleNotFoundError`
at the dense retrieval factory boundary. Optional dependencies
were not installed or removed for this reproduction.

Invalid mode validation used the actual retrieval selector.

#### Implementation

The exception boundary was added to
`ai-service/app/main.py`, surrounding only the awaited
`build_sop_rag_provider()` assignment.

On initialization failure, the application records the static
warning and continues with `rag_provider=None`:

```text
SOP RAG initialization failed; continuing without SOP RAG provider.
```

The warning excludes raw exception details and traceback data.

The existing `SopService` provider-unavailable response is reused.
No new API fields or response contracts were introduced.

The application does not automatically switch retrieval modes
or retry RAG initialization inside the active lifespan.
A subsequent lifespan may initialize a new provider.

Classifier and guardrail failures remain outside the new
exception handler. Missing guardrail behavior remains fail-closed.
Cancellation and unrelated runtime startup errors still propagate.

The reviewed E13 model, C2-R4B threshold `0.39`, domain rules,
intent evidence, generation failover, retrieval selector,
configuration lock, and SOP document are unchanged.

#### Test changes

| File | Change |
|---|---|
| `ai-service/tests/test_rag_runtime_startup.py` | Revise LC-08 and add LC-11/LC-12 |
| `ai-service/tests/test_rag_startup_failure_integration.py` | Add three HTTP integration cases |

LC-08 previously required application startup to fail when
the RAG factory raised an exception. The expected behavior was
revised following the reviewer decision that RAG is optional.

All unrelated lifecycle test functions were preserved.

Five new pytest cases were added: two lifecycle cases and
three HTTP integration cases.

#### Acceptance results

| ID | Verification | Result |
|---|---|---|
| LC-08 | Factory RuntimeError permits degraded startup | PASS |
| LC-11 | Async cancellation propagates | PASS |
| LC-12 | New lifespan recovers after transient RAG failure | PASS |
| FI-01 | R4C missing optional dependency | PASS |
| FI-02 | Invalid retrieval mode | PASS |
| FI-08 | Missing guardrail remains fail-closed | PASS |

The following assertions were exercised within both FI-01
and FI-02:

| Acceptance criterion | R4C missing dependency | Invalid mode |
|---|---|---|
| Application startup | PASS | PASS |
| Exactly one safe application warning | PASS | PASS |
| No synthetic secret in captured logs | PASS | PASS |
| POST /predict-intent returns HTTP 200 | PASS | PASS |
| GET /health returns HTTP 200 | PASS | PASS |
| SOP uses existing provider-unavailable fallback | PASS | PASS |
| Stock returns simulated database result | PASS | PASS |
| Sales returns simulated database result | PASS | PASS |
| Complaint routing remains available | PASS | PASS |
| Actual guardrail rejects unrelated request | PASS | PASS |
| Guardrail threshold remains 0.39 | PASS | PASS |
| No generation calls | PASS | PASS |
| Backend client closed after shutdown | PASS | PASS |
| Owned lifecycle state removed | PASS | PASS |

The synthetic stock fixture returned 12 units for Paha Atas
in the freezer. The synthetic sales fixture returned aggregate
revenue of Rp1.250.000 for 16 December 2026.
These values are test data, not production business records.

#### Regression results

| Verification | Result |
|---|---|
| Before-fix reproduction | 2/2 reproduced |
| Targeted regression | 131/131 PASS |
| Targeted test files | 8 |
| Targeted execution duration | 9.00 seconds |
| RAG lifecycle tests | 12/12 PASS |
| Guardrail lifecycle tests | 8/8 PASS |
| New failure isolation HTTP cases | 3/3 PASS |
| Required revision acceptance | 6/6 PASS |
| Existing combined HTTP integration | 10/10 PASS |
| Simulated generation failover | 4/4 PASS, included in combined HTTP tests |
| Previous full regression | 1538/1538 PASS |
| Revised full regression | 1543/1543 PASS |
| Sentiment-related regression | 97/97 PASS |
| Failed / errors / skipped | 0 / 0 / 0 |
| Full regression duration | 23.53 seconds |
| Pytest exit code | 0 |
| Expected test count | MATCH |

The targeted and acceptance results are subsets of the full
regression suite. They must not be added to the full regression
count as independent test cases.

The sentiment-related count was obtained from JUnit test names
or class names containing `sentiment`. It is an automated
regression count, not a sentiment accuracy metric.

#### Dependency and configuration integrity

| Verification | Result |
|---|---|
| Python | 3.11.9 |
| pytest | 9.2.0 |
| Dependency integrity (`pip check`) | PASS |
| Source fingerprints before/after testing | 21/21 MATCH |
| Locked AI-09 files | 7/7 unchanged |
| E13 SHA256 | MATCH |
| SOP SHA256 | MATCH |
| Revision scope before documentation | 3/3 MATCH |
| Process environment restoration | PASS |
| Official evaluation repeated | NO |

Three dependency deprecation warnings were recorded:
one from the OpenTelemetry import path and two associated
with Google GenAI/Aiohttp client classes.

No dependency upgrades were performed as part of this revision.

#### Evidence

Local evidence directory: `AI-Integration-Evidence`, outside
the repository.

| Evidence | Filename |
|---|---|
| Before-fix reproduction | `PR72-rag-startup-before-fix-20261216-151951.log` |
| Targeted regression log | `PR72-rag-failure-targeted-20261216-152827.log` |
| Targeted JUnit report | `PR72-rag-failure-targeted-20261216-152827.xml` |
| Full regression log | `PR72-rag-failure-full-regression-20261216-153050.log` |
| Full regression JUnit report | `PR72-rag-failure-full-regression-20261216-153050.xml` |

Reproduction commands, using the virtual environment and
isolated non-production testing configuration:

```bash
python -m pytest tests/test_rag_runtime_startup.py tests/test_rag_startup_failure_integration.py tests/test_guardrail_runtime_startup.py -v

python -m pytest tests/test_guardrail_runtime_integration.py tests/test_combined_rag_guardrail_integration.py tests/test_sop_retriever_selector.py tests/test_sop_runtime.py tests/test_chat_service.py -v

python -m pytest tests -q

python -m pip check
```

#### Scope and residual limitations

The acceptance cases use actual FastAPI lifespan, actual E13,
actual C2-R4B, actual retrieval mode validation, and the actual
RAG factory orchestration.

The missing optional dependency is simulated rather than
reproduced by uninstalling packages. External backend responses
use `httpx.MockTransport`.

No actual generation provider was called during the degraded
startup acceptance cases.

The full regression includes sentiment-related tests. However,
a dedicated `/analyze-sentiment` HTTP request during degraded
RAG startup was not exercised in the new integration cases.

The new handler does not cover failures before application
lifespan, process-level resource exhaustion, or initialization
that never returns or raises. Partial R4C initialization resource
cleanup and multi-worker resource capacity remain unverified.

Actual Gemini and Ollama combined acceptance, human semantic
evaluation, production backend/Supabase E2E, hosting RAM, and
deployed latency remain pending. The mentor's ten-second latency
target is not established by automated regression execution time.

The SOP document remains a draft.

Official AI-09 acceptance remains FAIL under the previously
approved baseline decision. There was no retraining, threshold
tuning, retrieval tuning, timeout change, or repetition of the
official blind evaluation.

#### Conclusion

Both reviewed startup failures are isolated successfully in
local integration testing, while mandatory runtime functionality,
existing routing, lifecycle cleanup, and guardrail fail-closed
behavior remain intact.

The revised implementation passes 1543/1543 automated tests
and all six revision acceptance cases.

The revision is ready for independent re-review after final
integrity verification and publication to PR #72.
Merge approval remains the responsibility of the project lead.
