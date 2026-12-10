import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

# Claude Desktop launches this from another folder: make .env and data/ resolve here
os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP  # noqa: E402

TEST = "--test" in sys.argv

# stdout carries the MCP protocol, so all model-loading logs go to stderr
with redirect_stdout(sys.stderr):
    from contradiction import _nli
    from memory import Recall
    from vector_index import get_embedder

    mem = Recall(policy=os.getenv("RECALL_POLICY", "rules"), ephemeral=TEST)
    get_embedder()
    _nli()

mcp = FastMCP("recall")


@mcp.tool()
def remember(text: str) -> str:
    """Save what the user tells you about themselves: where they live, work, study,
    preferences, people, pets, plans, schedule. Pass the user's own words.
    Recall decides whether to add, update, archive the old version, or ignore a duplicate.
    Call this whenever the user shares a personal fact or a change to one."""
    with redirect_stdout(sys.stderr):
        out = mem.remember(text)
        mem.maintain()
    if not out:
        return "Nothing to remember."
    return "\n".join(f"{x['action']}: {x['fact']}" for x in out)


@mcp.tool()
def recall(query: str) -> str:
    """Look up what you know about the user. Call this BEFORE answering any personal
    question (where they live, what they like, who someone is, their plans).
    Returns [current] facts, plus [archived] past facts with dates when the query
    asks about the past ("before", "used to", "previously")."""
    with redirect_stdout(sys.stderr):
        return mem.recall_text(query)


@mcp.tool()
def forget(query: str) -> str:
    """Permanently delete the memory that best matches the query.
    Only call this when the user explicitly asks you to forget something."""
    with redirect_stdout(sys.stderr):
        text = mem.forget(query)
    return f"Forgot: {text}" if text else "No matching memory found."


@mcp.tool()
def history(subject: str = "") -> str:
    """Show how a fact changed over time, with dates. subject is a category like
    residence, work, education, pets, food, hobbies. Leave empty to list all subjects."""
    if not subject:
        subs = sorted({m["subject"] for m in mem.s.all()})
        return "Subjects: " + ", ".join(subs) if subs else "No memories yet."
    rows = mem.history(subject)
    if not rows:
        return f"No memories for '{subject}'."
    lines = []
    for m in rows:
        end = (m["valid_to"] or "?")[:10] if m["status"] == "archived" else "now"
        lines.append(f"[{m['status']}] {m['text']} ({m['valid_from'][:10]} → {end})")
    return "\n".join(lines)


if __name__ == "__main__":
    if TEST:
        log = lambda *a: print(*a, file=sys.stderr)
        log("remember →", remember("I live in Chennai and I love coffee."))
        log("remember →", remember("I moved to Bangalore and quit coffee."))
        log("recall(now) →\n" + recall("Where do I live?"))
        log("recall(before) →\n" + recall("Where did I live before?"))
        log("history →\n" + history("residence"))
        log("subjects →", history())
        log("forget →", forget("coffee"))
        log("Step 14 local test OK")
    else:
        mcp.run()