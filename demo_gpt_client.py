import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config
from llm import client

ROOT = Path(__file__).parent
SERVER = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])

SYSTEM = """You are a helpful assistant with long-term memory through the Recall tools.
Before answering any personal question, call recall.
When the user shares a personal fact or a change, call remember with their words.
Only state personal facts that appear in the recall results.
Answer each part of the question separately: give what the results contain,
and say "I don't know" only for the parts they don't cover. Never guess.
Answer briefly."""


async def ask(prompt: str):
    with open(os.devnull, "w") as quiet:
        async with stdio_client(SERVER, errlog=quiet) as (r, w):
            async with ClientSession(r, w) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                oa_tools = [{"type": "function", "function": {
                    "name": t.name, "description": t.description or "",
                    "parameters": t.inputSchema}} for t in tools]
                print(f"[GPT · {config.LLM_MODEL}] connected to Recall: "
                      f"{', '.join(t.name for t in tools)}\n")
                print(f"You: {prompt}")

                msgs = [{"role": "system", "content": SYSTEM},
                        {"role": "user", "content": prompt}]
                for _ in range(5):
                    resp = client().chat.completions.create(
                        model=config.LLM_MODEL, messages=msgs, tools=oa_tools,
                        temperature=0, reasoning_effort="low")
                    m = resp.choices[0].message
                    if not m.tool_calls:
                        print(f"\nGPT: {m.content}")
                        return
                    msgs.append({"role": "assistant", "content": m.content or "",
                                 "tool_calls": [tc.model_dump() for tc in m.tool_calls]})
                    for tc in m.tool_calls:
                        args = json.loads(tc.function.arguments or "{}")
                        print(f"  → {tc.function.name}({args})")
                        res = await session.call_tool(tc.function.name, args)
                        text = "\n".join(c.text for c in res.content
                                         if getattr(c, "type", "") == "text")
                        print("  ← " + text.replace("\n", "\n    "))
                        msgs.append({"role": "tool", "tool_call_id": tc.id, "content": text})


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Usage: python demo_gpt_client.py "Where do I live?"')
    asyncio.run(ask(" ".join(sys.argv[1:])))