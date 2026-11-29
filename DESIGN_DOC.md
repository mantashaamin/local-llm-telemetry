# Engineering Design Doc: Local LLM Telemetry & Memory-Managed CLI

**Author:** [Your Name]  
**Hardware:** Mac M4 (136 GB free storage)  
**Status:** In Progress  
**Target:** Project 1 of 6 (Applied AI Engineering Portfolio)

---

## 1. Problem Statement
Standard LLM interfaces treat inference as a black box. Because LLMs are stateless, multi-turn conversations require re-sending the entire chat history on every turn. Without visibility or memory control, this causes:
- **Latency Degradation:** Time-To-First-Token (TTFT) increases as prompt size grows.
- **Memory Bloat:** Local RAM / KV Cache fills up over long sessions.
- **Zero Observability:** Users cannot see token counts, generation speed (TPS), or prefill vs. decode bottlenecks.

## 2. Goals & Non-Goals
**Goals:**
- Run 100% offline on Mac M4 with zero paid tools or API keys.
- Stream responses token-by-token in the terminal.
- Measure and display live TTFT, TPS, and input/output token counts after every turn.
- Cap token growth using a Sliding Window memory trimmer while always preserving the System Prompt.

**Non-Goals:**
- Building a web UI or mobile app (CLI-only for speed and focus).
- Fine-tuning or training a model from scratch.

## 3. Tech Stack & Rationale (Alternatives Considered)
| Problem to Solve | Chosen Tool (Free) | Why We Chose It | Alternative Rejected & Why |
| :--- | :--- | :--- | :--- |
| Local Inference Server | **Ollama** | Native Apple Silicon (Metal) acceleration, zero config, runs on `localhost:11434`. | OpenAI / Groq APIs (requires API keys & internet). |
| LLM Model | **Llama 3.2 (3B, 4-bit)** | ~2.0 GB disk footprint, fast on M4, won't crash RAM. | Llama 3 70B / 8B FP16 (too heavy for local storage/RAM). |
| Language & Client | **Python 3 + `ollama` SDK** | Standard AI engineering stack, lightweight. | LangChain (unnecessary abstraction for Project 1). |
| Telemetry Timing | **Python `time` module** | Built-in, zero dependencies, microsecond precision. | External observability platforms (paid/cloud). |

## 4. Architecture & My Approach
**Modular 3-File Design:**
- `main.py` — Terminal chat loop, Ollama streaming calls, orchestration.
- `memory.py` — Conversation history state and Sliding Window trimming logic.
- `telemetry.py` — Latency math (TTFT, TPS, nanosecond-to-second conversion) and CLI metrics formatting.

**Execution Pipeline:**
`User Input` -> `Memory Manager (Trim)` -> `Ollama Local Stream` -> `Live Print + First-Token Timer` -> `Telemetry Bar`

---

## 5. Build Log: What Worked vs. What Failed
*(Update this section every day as you code)*


### Day 1 — Environment & Ollama Setup
- **What worked:** Installed Ollama, pulled `llama3.2:3b` (~2 GB), initialized Git/project structure, and verified local Python-to-Ollama inference (`OK` response).
- **What failed / Errors hit:** Hit `zsh: command not found: pip` and `ModuleNotFoundError: No module named 'ollama'` in VS Code terminal; accidentally created duplicate virtual environments (`.venv` and `venv`).
- **How I fixed it:** Activated `venv`, installed the SDK using `pip3 install ollama` (will use `python3 -m pip install` going forward), and deleted the extra `.venv` folder.

### Day 2 — Core Streaming Loop
- **What worked:** Built the local streaming CLI in `main.py`; verified token-by-token streaming and multi-turn memory with `llama3.2:3b`.
- **What failed / Errors hit:** Hit `ResponseError: model 'llama2.2:3b' not found (404)` due to a typo in the model name; minor f-string formatting miss on the startup banner.
- **How I fixed it:** Corrected the model string to `llama3.2:3b` and fixed the f-string formatting.

### Day 3 — Telemetry Engine (TTFT & TPS)
- **What worked:** Built `telemetry.py` and wired it into `main.py`; captured live TTFT, TPS, and token counts across a 5-turn local test.
- **Key observations:** Observed cold-start latency (2.84s TTFT on Turn 1 vs. 0.13s warm), 27x input token bloat (45 -> 1,209 tokens), and slight TPS decay (18.9 -> 17.8 tok/s) as context grew.
- **What failed / Errors hit:** None — worked on the first run.

### Day 4 — Sliding Window Memory Trimmer
- **What worked:** Built `ChatMemory` in `memory.py` (`max_messages=6`) and wired it into `main.py`. Verified that Turn 1 ("Falcon-9") was dropped by Turn 5 (`Dropped: 4`).
- **Key systems discovery:** Trimming from the front of the history caused **KV Prefix Cache Invalidation**—TTFT jumped from 0.12s (cached) to 2.57s–2.83s (full re-prefill) the moment messages started dropping.
- **What failed / Errors hit:** None — worked on the first run.

---

## 6. M4 Benchmark Proof (Before vs. After Trimming)
*(Fill this in on Day 4 — this goes straight into your GitHub README)*

## 6. M4 Benchmark Proof (Before vs. After Trimming)
*Model: `llama3.2:3b` (4-bit) on Apple Silicon M4*

| Turn # | Input Tokens (No Trim) | TTFT (No Trim) | Input Tokens (With Trim) | TTFT (With Trim) | Avg Speed (TPS) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Turn 1 | 45 | 2.84s *(cold start)* | 45 | 0.31s *(warm)* | 46.4 tok/s |
| Turn 3 | 632 | 0.13s | 459 | 0.12s *(KV hit)* | 43.0 tok/s |
| Turn 5 | 1,209 | 0.16s | 1,146 *(4 dropped)* | 2.83s *(KV miss)* | 41.8 tok/s |
---

## 7. Future Scope (v2 Ideas)
- **Token-Based Trimming:** Trim by exact token budget (e.g., max 2,000 tokens) instead of message count.
- **Rolling Summarization:** Summarize dropped messages instead of deleting them outright so long-term context isn't lost.
- **Session Persistence:** Save and reload chat sessions from a local SQLite or JSON file.
- **Model Benchmarking Mode:** Automatically run the same prompt across 2–3 local models (`llama3.2:3b`, `qwen2.5:3b`, `phi3`) and export a CSV comparison.