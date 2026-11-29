# — Loads Python's stopwatch and the local Ollama client.
import time
from ollama import chat 

# — Imports your two custom modules so main.py stays clean.
from memory import ChatMemory
from telemetry import calculate_metrics, format_metrics_bar

# — Config variables at the top so you can swap models or instructions easily.
MODEL = "llama3.2:3b"
SYSTEM_PROMPT = "You are a concise, sharp AI engineering assistant."

# — Creates your memory manager with a 6-message sliding window.
memory = ChatMemory(system_prompt=SYSTEM_PROMPT, max_messages=6)

# — Tracks cumulative stats across the entire chat session for the /stats command.
session_turns = 0
total_in_tokens = 0
total_out_tokens = 0
tps_history = []

print(f"Local AI Chat started ({MODEL}). Commands: /clear, /stats, exit\n")

while True: # — Infinite loop that keeps the terminal chat alive until you quit.
    user_input = input("You: ").strip() # — Reads what you typed and strips extra spaces.

    # — Cleanly shuts down the loop.
    if user_input.lower() in ("exit", "quit"):
        print("Goodbye!")
        break

    # — Ignores accidental empty Enters.
    if not user_input:
        continue

    # — Utility Command 1: Clears chat history while keeping the system prompt intact.
    if user_input.lower() == "/clear":
        memory.clear()
        print("[System] Memory cleared. System prompt preserved.\n")
        continue

    # — Utility Command 2: Calculates average speed and prints overall session totals.
    if user_input.lower() == "/stats":
        avg_tps = sum(tps_history) / len(tps_history) if tps_history else 0.0
        print(
            f"[Session Stats] Turns: {session_turns} | Avg Speed: {avg_tps:.1f} tok/s | "
            f"Total Tokens: {total_in_tokens} in / {total_out_tokens} out | {memory.status()}\n"
        )
        continue

    # 1. Saves your prompt and trims old messages if over the limit.
    memory.add("user", user_input)

    # — Starts the stopwatch right before calling Ollama.
    start_time = time.perf_counter()

    # — Resets tracking variables fresh for each turn.
    first_token_time = None
    final_chunk = None
    full_reply = []

    print("AI: ", end="", flush=True)

    # 2. Send the trimmed message list to Ollama and ask for live chunks.
    stream = chat(
        model=MODEL,
        messages=memory.get_messages(),
        stream=True,
    )

    # — Loops through each piece of text as soon as Ollama generates it.
    for chunk in stream:
        token = chunk.message.content
        if token:
            if first_token_time is None: # — Stamps the exact moment the first token arrives (TTFT).
                first_token_time = time.perf_counter()
            # — Prints each token live on the same line and collects it to rebuild the full reply.
            print(token, end="", flush=True)
            full_reply.append(token) 
        # — Saves the last chunk because it carries Ollama's token counts and hardware duration.
        if chunk.done:
            final_chunk = chunk

    # — Stops the stopwatch once the reply finishes.
    end_time = time.perf_counter()
    print("\n")

    # 3. Joins all chunks into one string and saves the AI's reply to memory.
    memory.add("assistant", "".join(full_reply))

    # 4. — Runs the telemetry math and updates the cumulative session totals.
    metrics = calculate_metrics(start_time, first_token_time, end_time, final_chunk)
    session_turns += 1
    total_in_tokens += metrics["in_tokens"]
    total_out_tokens += metrics["out_tokens"]
    tps_history.append(metrics["tps"])

    # — Prints the combined Telemetry + Memory bar.
    print(f"{format_metrics_bar(metrics)} | {memory.status()}\n")