"""
Multi-turn conversational research & analysis agent.

Demonstrates three patterns using ClaudeSDKClient:
  1. Stateful multi-turn conversation — context is preserved across turns
  2. Session resumption — continue a conversation across process restarts
  3. Session history — inspect past sessions and their messages

Compare to research_agent.py which uses the stateless query() function where
every call is independent and no context carries over.
"""
import asyncio
import os
import sys

from dotenv import load_dotenv

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    SDKSessionInfo,
    SessionMessage,
    TextBlock,
    get_session_messages,
    list_sessions,
)

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "claude-haiku-4-5-20251001"

SYSTEM_PROMPT = (
    "You are an expert health and nutrition research analyst specializing in human "
    "physiology and biochemistry. You maintain full context across the entire "
    "conversation — when answering follow-up questions, build explicitly on what was "
    "discussed earlier rather than restating it. Reference prior exchanges by name "
    "when synthesizing or contrasting ideas."
)

SEPARATOR = "=" * 60


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def send_and_print(
    client: ClaudeSDKClient, prompt: str, label: str = ""
) -> ResultMessage | None:
    """Send a prompt and stream the response to stdout. Returns the ResultMessage."""
    if label:
        print(f"\n{SEPARATOR}")
        print(f"  {label}")
        print(SEPARATOR)

    print(f"\nYou: {prompt}")
    print("\nClaude: ", end="", flush=True)

    await client.query(prompt)

    result: ResultMessage | None = None
    async for message in client.receive_response():
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text, end="", flush=True)
        elif isinstance(message, ResultMessage):
            result = message

    if result:
        print(
            f"\n\n[Turn {result.num_turns} | "
            f"Cost: ${result.total_cost_usd:.4f} | "
            f"Session: {result.session_id[:8]}...]"
        )

    return result


# ---------------------------------------------------------------------------
# Example 1 — Multi-turn conversation with growing context
# ---------------------------------------------------------------------------


async def example_1_multi_turn() -> str | None:
    """
    A fresh research conversation where every follow-up builds on prior answers.
    Claude never needs to be re-briefed — the session carries full context.

    Returns the session_id so Example 2 can resume it.
    """
    print(f"\n{SEPARATOR}")
    print("EXAMPLE 1: Multi-Turn Conversational Research")
    print("Topic: Protein digestion — progressive deep dive")
    print(SEPARATOR)

    options = ClaudeAgentOptions(system_prompt=SYSTEM_PROMPT, model=MODEL)
    session_id: str | None = None

    async with ClaudeSDKClient(options=options) as client:
        # Turn 1 — broad opening question
        result = await send_and_print(
            client,
            "Give me a high-level overview of how the human body digests protein, "
            "from swallowing to absorption.",
            label="Turn 1 — Overview",
        )

        # Turn 2 — drill into something from Turn 1 (no re-briefing needed)
        result = await send_and_print(
            client,
            "You mentioned trypsinogen and the enzymatic cascade. Walk me through "
            "exactly how trypsinogen becomes active trypsin, and why the cascade "
            "design is physiologically necessary.",
            label="Turn 2 — Enzyme Activation Cascade",
        )

        # Turn 3 — link to a clinical consequence
        result = await send_and_print(
            client,
            "Given how that activation cascade works, what goes wrong in acute "
            "pancreatitis? What breaks the safeguard?",
            label="Turn 3 — Clinical Link: Pancreatitis",
        )

        # Turn 4 — synthesize everything into a practical conclusion
        result = await send_and_print(
            client,
            "Connecting the cascade mechanics and the failure mode you just "
            "described — what does this imply for someone managing chronic "
            "pancreatitis who still wants to maintain adequate protein intake?",
            label="Turn 4 — Synthesis: Clinical Nutrition Strategy",
        )

        if result:
            session_id = result.session_id

    return session_id


# ---------------------------------------------------------------------------
# Example 2 — Resume the session from Example 1
# ---------------------------------------------------------------------------


async def example_2_resume(session_id: str) -> None:
    """
    Resume the conversation from Example 1 in a new process context.
    Claude has full memory of everything said in that session — no re-briefing.
    """
    print(f"\n{SEPARATOR}")
    print("EXAMPLE 2: Session Resumption — Cross-Process Memory")
    print(f"Resuming session: {session_id[:8]}...")
    print(SEPARATOR)

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=MODEL,
        resume=session_id,  # reconnect to the existing session
    )

    async with ClaudeSDKClient(options=options) as client:
        # Claude immediately knows the full prior conversation
        await send_and_print(
            client,
            "Without me repeating anything, summarise the key insights from our "
            "conversation so far, then identify what we still haven't covered about "
            "protein digestion.",
            label="Turn 5 (resumed) — Summary & Gap Analysis",
        )

        # Extend the conversation with a new angle
        await send_and_print(
            client,
            "You mentioned absorption earlier. Go deeper on PEPT1 — how is its "
            "expression regulated, and how does chronic pancreatitis (which we "
            "discussed) affect peptide absorption via that transporter?",
            label="Turn 6 (resumed) — PEPT1 & Pancreatic Disease Interaction",
        )


# ---------------------------------------------------------------------------
# Example 3 — Inspect session history
# ---------------------------------------------------------------------------


async def example_3_history(session_id: str) -> None:
    """
    Show how to inspect session metadata and retrieve message history —
    useful for logging, auditing, or building a conversation UI.
    """
    print(f"\n{SEPARATOR}")
    print("EXAMPLE 3: Session History & Metadata")
    print(SEPARATOR)

    # List the most recent sessions for this project
    print("\n--- Recent sessions (last 3) ---")
    sessions: list[SDKSessionInfo] = list_sessions(limit=3)
    for s in sessions:
        title = s.custom_title or s.summary or "(no summary)"
        print(f"  [{s.session_id[:8]}...] {title}")
        print(f"    Branch: {s.git_branch or 'n/a'} | Last modified: {s.last_modified}")

    # Retrieve the first 8 messages from our session
    print(f"\n--- Messages from session {session_id[:8]}... (first 8) ---")
    messages: list[SessionMessage] = get_session_messages(session_id=session_id, limit=8)
    for i, msg in enumerate(messages, 1):
        # msg.message is a dict; extract a short preview
        content = msg.message
        if isinstance(content, dict):
            role = content.get("role", msg.type)
            raw = content.get("content", "")
            if isinstance(raw, list):
                # content blocks — grab text from first block
                text = next(
                    (b.get("text", "") for b in raw if isinstance(b, dict) and b.get("type") == "text"),
                    str(raw),
                )
            else:
                text = str(raw)
        else:
            role = msg.type
            text = str(content)

        preview = text[:100].replace("\n", " ")
        print(f"  [{i}] {role}: {preview}...")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


async def main() -> None:
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
        sys.exit(1)

    print("=== Conversational Research & Analysis Agent ===")
    print(f"Model: {MODEL} | Mode: stateful multi-turn\n")

    # Example 1: fresh multi-turn conversation
    session_id = await example_1_multi_turn()

    if session_id:
        # Example 2: resume that session in a "new process" (same process here,
        # but the resume= flag reconnects to the stored session state)
        await example_2_resume(session_id)

        # Example 3: inspect session metadata and message history
        await example_3_history(session_id)
