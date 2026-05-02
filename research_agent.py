import asyncio
import os
import sys
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    ResultMessage,
    TextBlock,
)

load_dotenv()

SYSTEM_PROMPT = (
    "You are an expert health and nutrition research analyst specializing in human "
    "physiology and biochemistry. Provide thorough, evidence-based analysis with clear "
    "scientific explanations appropriate for an educated general audience."
)

PROTEIN_DIGESTION_QUERIES = [
    (
        "Give me an overview of how the human body digests protein, covering each stage "
        "from ingestion in the mouth through the stomach and into the small intestine "
        "until final absorption.",
        "Protein Digestion Overview",
    ),
    (
        "Which enzymes are involved in breaking down dietary proteins? For each enzyme, "
        "state where it is secreted, what activates it, and which specific peptide bonds "
        "it cleaves (e.g. pepsin, trypsin, chymotrypsin, elastase, carboxypeptidases).",
        "Digestive Enzymes in Protein Breakdown",
    ),
    (
        "How does the small intestine absorb amino acids and small peptides after proteins "
        "are digested? Explain the role of transporters such as PEPT1, active transport "
        "mechanisms, and how absorbed amino acids enter the bloodstream.",
        "Amino Acid Absorption Mechanisms",
    ),
    (
        "What factors can impair protein digestion efficiency? Cover low stomach acid "
        "(hypochlorhydria), pancreatic enzyme deficiencies, effects of cooking and food "
        "preparation on protein structure, gut microbiome influence, and age-related changes.",
        "Factors Affecting Protein Digestion Efficiency",
    ),
]


async def run_research_query(prompt: str, label: str = "") -> None:
    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-haiku-4-5-20251001",
    )

    separator = "=" * 60
    if label:
        print(f"\n{separator}")
        print(f"RESEARCH QUERY: {label}")
        print(separator)

    print(f"Q: {prompt}\n")
    print("A:")

    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            input_tokens = message.usage.get("input_tokens", 0) if message.usage else 0
            output_tokens = message.usage.get("output_tokens", 0) if message.usage else 0
            print(
                f"\n[Cost: ${message.total_cost_usd:.4f} | "
                f"Input: {input_tokens} tokens | "
                f"Output: {output_tokens} tokens | "
                f"Duration: {message.duration_ms}ms]"
            )


async def main() -> None:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.")
        sys.exit(1)

    print("=== Protein Digestion Research Agent ===")
    print("Model: claude-haiku-4-5-20251001 (stateless query mode)\n")

    for prompt, label in PROTEIN_DIGESTION_QUERIES:
        await run_research_query(prompt, label)
