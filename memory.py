class ChatMemory: # — Blueprint for an object that holds and manages your conversation history.
    """Manages conversation history with a Sliding Window to cap token growth."""

    def __init__(self, system_prompt, max_messages=6): # — Runs once when you create memory; sets up its starting state.
        self.system_message = {"role": "system", "content": system_prompt} # — Stores the system prompt separately so it can never be accidentally deleted.
        self.max_messages = max_messages # — Sets the maximum number of recent messages to keep (default 6 = 3 full turns).
        self.history = [] # — Empty list that stores the actual User and AI messages.
        self.dropped_count = 0 # — Counter tracking how many old messages have been trimmed so far.
        
    # — Adds a new message ("user" or "assistant") to self.history.
    def add(self, role, content): 
        """Adds a message and trims the oldest ones if the window limit is exceeded."""
        self.history.append({"role": role, "content": content})
        
        #— Checks if the history just went over the 6-message limit.
        if len(self.history) > self.max_messages:
            excess = len(self.history) - self.max_messages # — Calculates how many extra messages need to be removed.
            self.history = self.history[excess:] # — Slices off the oldest messages from the front of the list.
            self.dropped_count += excess # — Updates the total dropped counter for your status bar.

    def get_messages(self): # — Returns [self.system_message] + self.history so Ollama always receives the protected system prompt first, followed by the trimmed chat.
        """Returns the protected system prompt + the trimmed recent history."""
        return [self.system_message] + self.history

    def clear(self): # — Empties self.history and resets dropped_count to 0 while keeping the system prompt.
        """Resets chat history while keeping the system prompt intact."""
        self.history = []
        self.dropped_count = 0

    def status(self): # — Returns the short Memory: X/6 msgs (Dropped: Y) string for your terminal.
        """Returns a short summary of current memory usage."""
        return f"Memory: {len(self.history)}/{self.max_messages} msgs (Dropped: {self.dropped_count})"