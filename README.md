



https://github.com/user-attachments/assets/6314f928-73e2-48a0-8091-72ddee499930





# Local LLM Telemetry & Memory-Managed CLI

A 100% offline, zero-API-key terminal interface for local LLMs built to measure inference physics (**TTFT**, **TPS**, **token growth**) and manage context windows via a Sliding Window trimmer.

## Why I Built This
Standard chat interfaces hide what happens under the hood during inference. Because LLMs are stateless, multi-turn chats require re-sending the entire history on every turn—causing token bloat and RAM pressure. This tool acts as a live telemetry dashboard and memory controller running locally on Apple Silicon.

## Key Features
- **100% Offline & Free:** Runs `llama3.2:3b` (4-bit quantized, ~2 GB) locally via Ollama with zero cloud dependencies or API keys.
- **Token-by-Token Streaming:** Real-time terminal streaming with microsecond stopwatch timing.
- **Live Inference Telemetry:** Tracks Time-To-First-Token (TTFT), Tokens-Per-Second (TPS), and input/output token counts on every turn.
- **Sliding Window Memory Manager:** Caps chat history (`max_messages=6`) while permanently protecting the system prompt.
- **CLI Controls:** Built-in `/stats` (session averages) and `/clear` (memory reset) commands.

## Architecture
- `main.py` — Terminal chat loop, Ollama streaming client, and CLI commands.
- `memory.py` — `ChatMemory` class implementing sliding-window context trimming.
- `telemetry.py` — Latency math (TTFT, nanosecond-to-second conversion, TPS) and formatting.
- `DESIGN_DOC.md` — Full engineering design doc, build log, and trade-offs.

## Mac M4 Benchmark Results (`llama3.2:3b`, 4-bit)
| Turn # | Input Tokens (No Trim) | TTFT (No Trim) | Input Tokens (With Trim) | TTFT (With Trim) | Avg Speed (TPS) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Turn 1 | 45 | 2.84s *(cold start)* | 45 | 0.31s *(warm)* | 46.4 tok/s |
| Turn 3 | 632 | 0.13s | 459 | 0.12s *(KV hit)* | 43.0 tok/s |
| Turn 5 | 1,209 | 0.16s | 1,146 *(4 dropped)* | 2.83s *(KV miss)* | 41.8 tok/s |

### Key Systems Discovery: KV Prefix Cache Invalidation
While implementing the sliding window successfully capped memory growth, live telemetry revealed a critical trade-off: **dropping old messages from the front of the list invalidates Ollama's KV prefix cache**. When trimming triggered on Turn 4–5, TTFT spiked ~20x (from `0.12s` to `2.83s`) because the engine had to re-prefill the shifted prompt from scratch.

## Quick Start (Run Locally in 2 Minutes)
1. Install [Ollama](https://ollama.com) and pull the 2 GB model:
   ```bash
   ollama pull llama3.2:3b
