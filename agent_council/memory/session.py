from agent_council.providers import Target


class SessionMemory:
    """In-session context window. Auto-compresses with Haiku when it grows too long."""

    def __init__(self, max_exchanges: int = 10):
        self.exchanges: list[dict] = []
        self.summary = ""
        self.max_exchanges = max_exchanges
        self.target = Target("anthropic", "claude-haiku-4-5-20251001")

    def add(self, question: str, perspectives: dict, decision: str) -> None:
        self.exchanges.append({
            "q": question,
            "agents": list(perspectives.keys()),
            "decision": decision,
        })
        if len(self.exchanges) > self.max_exchanges:
            try:
                self._compress()
            finally:
                self.exchanges = self.exchanges[-min(3, self.max_exchanges):]

    def _compress(self) -> None:
        history = "\n".join(
            f"Q: {e['q']}\nDecision: {e['decision']}" for e in self.exchanges
        )
        self.summary = self.target.ask(
            "Summarise this decision history in four bullet points.",
            [{"role": "user", "content": history}], 400).text

    def get_context(self) -> str:
        parts: list[str] = []
        if self.summary:
            parts.append(f"Prior session summary:\n{self.summary}")
        for e in self.exchanges:
            parts.append(f"Q: {e['q']}\nDecision: {e['decision']}")
        return "\n\n".join(parts)
