# AI-07 - R4C Runtime Memory Profile

## 1. Scope

- Benchmark date: 15 December 2026 (WIB).
- Recorded at: `2026-12-15T00:26:27.836595+07:00`.
- Tested commit: `89ffc4b2c0df9e35b6d16cb81222b5368f246371` (PR #48).
- Candidate: R4C, E5 semantic retrieval + BM25 + RRF.
- Actual persistent ChromaDB index and E5 model.
- Local FastAPI/Uvicorn service, one worker.
- Embedding inference on CPU.
- R4C loaded into the running AI service process
  through a benchmark harness, not production wiring.
- Original index copied and verified before execution.
- No Gemini or Ollama generation requests.

## 2. Environment

| Component | Value |
| --- | --- |
| Operating system | Windows, 64-bit Python |
| Python | 3.11.9 |
| CPU | Intel Core i7-13700HX |
| CPU cores / logical processors | 16 / 24 |
| Total visible system RAM | 11.71 GiB |
| Available system RAM after benchmark | 2.12 GiB |
| Embedding device | CPU |
| Worker count | 1 |
| chromadb | 1.5.9 |
| fastapi | 0.165.1 |
| numpy | 2.4.6 |
| onnxruntime | 1.32.0 |
| sentence-transformers | 6.3.0 |
| tokenizers | 0.23.3 |
| torch | 2.15.0 |
| transformers | 5.27.1 |
| uvicorn | 0.55.0 |

## 3. Measurement Method

Windows GetProcessMemoryInfo was used to record
process working set, peak working set and private bytes.

Working set is resident physical memory for the process.
Private bytes represent private committed memory,
not necessarily resident physical RAM.
These values must not be added together.

The persistent index was opened from a verified copy.
The AI service returned HTTP 200 before and after
R4C initialization and retrieval.

## 4. Memory Results

| Stage | Working set (MiB) | Private bytes (MiB) |
| --- | ---: | ---: |
| Python baseline | 27.73 | 18.48 |
| AI service ready, without R4C | 168.14 | 1617.79 |
| AI service with R4C, after warmup | 1297.13 | 2734.21 |
| After 10 retrieval calls | 1300.68 | 2744.62 |
| Idle after 10 seconds | 1300.69 | 2744.62 |

| Summary metric | Result |
| --- | ---: |
| Additional working set after R4C initialization | 1128.99 MiB |
| Process peak working set | 1349.73 MiB |
| Sampled peak private bytes | 2816.74 MiB |
| Idle working set | 1300.69 MiB |

## 5. Runtime Results

| Metric | Result |
| --- | ---: |
| AI service startup | 15.03 s |
| R4C initialization and warmup | 58.56 s |
| Warm retrieval calls | 10/10 |
| Mean retrieval latency | 158.39 ms |
| Median retrieval latency | 162.02 ms |
| Maximum retrieval latency | 302.40 ms |
| HTTP availability | 200 before and after R4C load |

All ten sequential retrieval calls returned three contexts.
This is a runtime and resource benchmark, not a new
retrieval accuracy evaluation.

## 6. Deployment Implications

The local working set after R4C warmup was approximately
1.27 GiB, with a peak working set of approximately 1.32 GiB.
Sampled peak private bytes were approximately 2.75 GiB.

- A 512 MiB or 1 GiB deployment is not recommended
  based on these local measurements.
- A 2 GiB deployment requires further measurement
  and has limited headroom.
- A 4 GiB deployment is a preliminary candidate
  for verification with one worker and external Ollama.
- These are recommendations, not verified hosting limits.

Retain R4C pending the team deployment decision.
If memory is insufficient, evaluate the existing R3
BM25 alternative and disclose the retrieval quality trade-off.

Load and reuse the embedding model and index once per
application lifecycle rather than on each request.

## 7. Limitations

- One Windows benchmark session on one device.
- Ten sequential retrieval requests and a 10-second idle period.
- No sustained concurrency or production load test.
- No complete production /chat integration.
- No Gemini/Ollama generation latency or memory measurement.
- Ollama process memory is excluded.
- Linux/container memory consumption remains unverified.
- Retrieval latency is not end-to-end chatbot latency.
- A non-blocking embedding API FutureWarning was observed.

Final memory acceptance requires measurement on the
actual deployment with all intended runtime components.

## 8. Evidence and Integrity

- RAM report SHA-256: `cffb5f2213f1308c8088e64c9f29ae0da36f9152a120a44535fcf03d72ab71d0`.
- RAM samples SHA-256: `34423f0cbe4f3567d2b32bd73b72a63ee8a4bbb05c020f19b36cc91b389b5bc9`.
- Original index unchanged.
- AI-09 configuration lock and evaluation artifacts preserved.
- No retraining or official guardrail evaluation performed.
- No application source, API contract, model or dataset modified.

The original JSON report and samples are retained in
the local AI-07 runtime audit directory.

## 9. Status

- RAM profiling: COMPLETED.
- Production deployment memory acceptance: PENDING.
- R4C/R3 deployment decision: PENDING TEAM REVIEW.
- AI-06 and AI-08 production integration: PENDING.
