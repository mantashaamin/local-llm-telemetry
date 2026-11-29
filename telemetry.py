def calculate_metrics(start_time, first_token_time, end_time, final_chunk): #— Takes your 3 stopwatch timestamps and Ollama's final data chunk to compute all performance stats.
    """Calculates TTFT, TPS, and token usage from a completed Ollama stream."""
    ttft = (first_token_time - start_time) if first_token_time else 0.0 # — Calculates Time-To-First-Token; defaults to 0.0 if the model returned nothing so it doesn't crash.
    total_time = end_time - start_time # — Measures the entire wall-clock duration of the turn from pressing Enter to the final word.

    # Safely pull token counts and generation duration from the final chunk
    in_tokens = getattr(final_chunk, "prompt_eval_count", 0) or 0 #  # — Safely grabs the input token count from Ollama's final chunk (falling back to 0 if missing or None).
    out_tokens = getattr(final_chunk, "eval_count", 0) or 0 # — Safely grabs the number of tokens the model generated.
    eval_duration_ns = getattr(final_chunk, "eval_duration", 0) or 0 # — Grabs how long Ollama spent generating tokens, which Ollama reports in nanoseconds.
   

    # Convert Ollama's nanoseconds to seconds
    eval_seconds = eval_duration_ns / 1_000_000_000 

    # Calculate Tokens-Per-Second (TPS)
    if eval_seconds > 0:
        tps = out_tokens / eval_seconds # — Calculates Tokens-Per-Second using Ollama's exact internal timer.
        # — Backup calculation using your Python stopwatch if Ollama's timer is 0; max(..., 0.001) prevents a divide-by-zero crash.
        
    else:
        decode_time = max(end_time - first_token_time, 0.001) if first_token_time else max(total_time, 0.001)
    # — Bundles all 5 numbers into one clean dictionary to pass back to main.py.
    return {
        "ttft": ttft,
        "tps": tps,
        "in_tokens": in_tokens,
        "out_tokens": out_tokens,
        "total_time": total_time,
    }

# format_metrics_bar
def format_metrics_bar(metrics): # — Takes that dictionary and turns it into a readable string for the terminal.
    """Formats the telemetry dictionary into a clean one-line terminal bar."""
    # — Builds the one-line bar; :.2f rounds to 2 decimal places (0.13s), and :.1f rounds to 1 decimal place (46.4 tok/s).
    return (
        f"[Telemetry] TTFT: {metrics['ttft']:.2f}s | "
        f"Speed: {metrics['tps']:.1f} tok/s | "
        f"Tokens: {metrics['in_tokens']} in / {metrics['out_tokens']} out | "
        f"Total: {metrics['total_time']:.2f}s"
    )