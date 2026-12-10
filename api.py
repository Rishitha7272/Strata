import asyncio
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

import config
from executor import Decision
from llm import client as llm_client
from memory import Recall

app = FastAPI(title="Recall API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

lock = threading.Lock()
settings: dict[str, Any] = {"policy": "rules", "day_offset": 0}
mem: Optional[Recall] = None


class Broadcaster:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def publish(self, event: str, data: dict | None = None) -> None:
        payload = json.dumps(data or {})
        for q in list(self._subscribers):
            if self._loop and self._loop.is_running():
                self._loop.call_soon_threadsafe(q.put_nowait, {"event": event, "data": payload})
            else:
                try:
                    q.put_nowait({"event": event, "data": payload})
                except Exception:
                    pass

    async def subscribe(self):
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.add(q)
        try:
            while True:
                item = await q.get()
                yield item
        finally:
            self._subscribers.discard(q)


events = Broadcaster()


@app.on_event("startup")
async def _on_startup() -> None:
    global mem
    events.set_loop(asyncio.get_running_loop())
    if mem is None:
        mem = Recall(policy=settings["policy"])


def now() -> datetime:
    return datetime.now() + timedelta(days=int(settings["day_offset"]))


def _label_memory(m: dict) -> dict:
    out = dict(m)
    out["label"] = "[archived]" if m.get("status") == "archived" else "[current]"
    return out


# ---------- Request Models ----------


class RememberIn(BaseModel):
    text: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    message: str
    history: list[ChatMessage] = []


class SettingsIn(BaseModel):
    policy: Optional[str] = None
    day_offset: Optional[int] = None


class DemoIn(BaseModel):
    scenario: str = "chennai"


# ---------- Routes ----------


@app.get("/api/health")
async def health():
    return {"status": "ok", "policy": settings["policy"], "day_offset": settings["day_offset"]}


@app.post("/api/remember")
async def remember(body: RememberIn):
    with lock:
        actions = mem.remember(body.text, now=now())
        mem.maintain(now=now())
    events.publish("memory.changed", {"actions": actions})
    return actions


@app.get("/api/recall")
async def recall(q: str = Query(""), k: int = Query(5, ge=1, le=50)):
    with lock:
        results = mem.recall(q, now=now(), k=k)
    return [_label_memory(m) for m in results]


@app.post("/api/chat")
async def chat(body: ChatIn):
    system_prompt = (
        "You are a helpful assistant with long-term memory through the Recall tools.\n"
        "Before answering any personal question, call recall.\n"
        "When the user shares a personal fact or a change, call remember with their words.\n"
        "Answer briefly."
    )
    oa_tools = [
        {
            "type": "function",
            "function": {
                "name": "remember",
                "description": "Store or update personal facts from the user's message.",
                "parameters": {
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "recall",
                "description": "Retrieve relevant memories for a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "k": {"type": "integer", "default": 5},
                    },
                    "required": ["query"],
                },
            },
        },
    ]

    msgs: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for h in body.history[-10:]:
        msgs.append({"role": h.role, "content": h.content})
    msgs.append({"role": "user", "content": body.message})

    tool_calls_log: list[dict[str, Any]] = []
    actions_log: list[dict[str, Any]] = []
    used_memories: list[dict[str, Any]] = []
    seen_mem_ids: set[str] = set()

    for _ in range(5):
        try:
            resp = llm_client().chat.completions.create(
                model=config.LLM_MODEL,
                messages=msgs,
                tools=oa_tools,
                temperature=0,
                reasoning_effort="low",
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"LLM error: {exc}")

        m = resp.choices[0].message
        if not m.tool_calls:
            if actions_log:
                events.publish("memory.changed", {"actions": actions_log})
            return {
                "reply": m.content or "",
                "tool_calls": tool_calls_log,
                "actions": actions_log,
                "used_memories": used_memories,
            }

        msgs.append(
            {
                "role": "assistant",
                "content": m.content or "",
                "tool_calls": [tc.model_dump() for tc in m.tool_calls],
            }
        )

        for tc in m.tool_calls:
            args = json.loads(tc.function.arguments or "{}")
            name = tc.function.name
            if name == "remember":
                text = args.get("text", body.message)
                with lock:
                    acts = mem.remember(text, now=now())
                    mem.maintain(now=now())
                actions_log.extend(acts)
                result_text = json.dumps(acts)
            elif name == "recall":
                query = args.get("query", body.message)
                k = int(args.get("k", 5))
                with lock:
                    mems = mem.recall(query, now=now(), k=k)
                for item in mems:
                    mid = item.get("id")
                    if mid and mid not in seen_mem_ids:
                        seen_mem_ids.add(mid)
                        used_memories.append(_label_memory(item))
                result_text = "\n".join(
                    f"{'[archived]' if x.get('status') == 'archived' else '[current]'} {x.get('text')}"
                    for x in mems
                ) or "No memories found."
            else:
                result_text = f"Unknown tool: {name}"

            tool_calls_log.append({"name": name, "args": args, "result": result_text})
            msgs.append({"role": "tool", "tool_call_id": tc.id, "content": result_text})

    if actions_log:
        events.publish("memory.changed", {"actions": actions_log})
    return {
        "reply": "I processed your request.",
        "tool_calls": tool_calls_log,
        "actions": actions_log,
        "used_memories": used_memories,
    }


@app.get("/api/memories")
async def list_memories(
    status: Optional[str] = Query(None),
    subject: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, ge=1, le=1000),
):
    with lock:
        rows = mem.s.all(status=status if status and status != "all" else None)

    if subject and subject != "all":
        rows = [r for r in rows if r.get("subject") == subject]
    if type and type != "all":
        rows = [r for r in rows if r.get("type") == type]
    if q:
        ql = q.lower()
        rows = [
            r
            for r in rows
            if ql in (r.get("text") or "").lower() or ql in (r.get("subject") or "").lower()
        ]
    if limit is not None:
        rows = rows[:limit]
    return rows


@app.get("/api/memories/{mem_id}")
async def get_memory(mem_id: str):
    with lock:
        row = mem.s.get(mem_id)
        if not row:
            raise HTTPException(status_code=404, detail="Memory not found")
        audit_rows = mem.s.audit(memory_id=mem_id)
    return {"memory": row, "audit": audit_rows}


@app.delete("/api/memories/{mem_id}")
async def delete_memory(mem_id: str):
    with lock:
        row = mem.s.get(mem_id)
        if not row:
            raise HTTPException(status_code=404, detail="Memory not found")
        mem.ex.apply(Decision("FORGET", target_id=mem_id, reason="user request"), now())
    events.publish("memory.changed", {"forgotten": mem_id})
    return {"forgotten": row.get("text")}


@app.get("/api/subjects")
async def list_subjects():
    with lock:
        rows = mem.s.all()
    counts: dict[str, dict[str, int]] = {}
    for r in rows:
        subj = r.get("subject") or "general"
        if subj not in counts:
            counts[subj] = {"active": 0, "archived": 0}
        if r.get("status") == "archived":
            counts[subj]["archived"] += 1
        else:
            counts[subj]["active"] += 1
    return [
        {"subject": s, "active": c["active"], "archived": c["archived"]}
        for s, c in sorted(counts.items())
    ]


@app.get("/api/history/{subject}")
async def subject_history(subject: str):
    with lock:
        rows = mem.history(subject)
    return sorted(rows, key=lambda r: r.get("valid_from") or "")


@app.get("/api/audit")
async def list_audit(
    action: Optional[str] = Query(None),
    policy: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
):
    with lock:
        rows = mem.s.audit()
    if action and action != "all":
        rows = [r for r in rows if r.get("action") == action]
    if policy and policy != "all":
        rows = [r for r in rows if r.get("policy") == policy]
    rows = sorted(rows, key=lambda r: r.get("time") or "", reverse=True)
    return rows[:limit]


@app.post("/api/maintenance")
async def run_maintenance():
    with lock:
        report = mem.maintain(now=now())
    if report:
        events.publish("memory.changed", {"maintenance": report})
    return report


@app.get("/api/settings")
async def get_settings():
    return dict(settings)


@app.put("/api/settings")
async def update_settings(body: SettingsIn):
    global mem
    with lock:
        if body.policy is not None and body.policy != settings["policy"]:
            if body.policy not in ("rules", "llm", "learned"):
                raise HTTPException(status_code=400, detail="Invalid policy")
            settings["policy"] = body.policy
            mem = Recall(policy=body.policy)
        if body.day_offset is not None:
            settings["day_offset"] = int(body.day_offset)
            report = mem.maintain(now=now())
            if report:
                events.publish("memory.changed", {"maintenance": report})
    events.publish("settings.changed", dict(settings))
    return dict(settings)


@app.post("/api/reset")
async def reset_store():
    global mem
    with lock:
        for row in mem.s.all():
            mem.ex.apply(Decision("FORGET", target_id=row["id"], reason="reset"), now())
        settings["day_offset"] = 0
        mem = Recall(policy=settings["policy"])
    events.publish("memory.changed", {"reset": True})
    events.publish("settings.changed", dict(settings))
    return {"status": "reset"}


@app.post("/api/demo")
async def load_demo(body: DemoIn):
    if body.scenario != "chennai":
        raise HTTPException(status_code=400, detail="Unknown scenario")
    base = datetime.now()
    story = [
        (0, "I live in Chennai and work at Infosys. I drink coffee every morning."),
        (0, "I have two dogs, Buddy and Max."),
        (150, "I switched jobs and now work at Zoho."),
        (240, "I moved to Bangalore and quit coffee."),
        (242, "I am busy with exams this week."),
    ]
    all_actions = []
    with lock:
        for day, text in story:
            t = base + timedelta(days=day)
            acts = mem.remember(text, now=t)
            mem.maintain(now=t)
            all_actions.extend(acts)
        settings["day_offset"] = 242
    events.publish("memory.changed", {"demo": body.scenario})
    events.publish("settings.changed", dict(settings))
    return {"scenario": body.scenario, "actions": all_actions}


@app.get("/api/eval/summary")
def eval_summary():
    results_dir = Path("eval/results")
    main_table = {}
    for sys_name in ("naive", "rules", "llm", "learned"):
        p = results_dir / f"{sys_name}.json"
        if p.exists():
            try:
                data = json.loads(p.read_text())
                main_table[sys_name] = data.get("stale", data)
            except Exception:
                pass

    ablations = {}
    abl_path = results_dir / "ablations.json"
    if abl_path.exists():
        try:
            ablations = json.loads(abl_path.read_text())
        except Exception:
            pass

    return {"main": main_table, "ablations": ablations}


@app.get("/api/eval/cases")
def eval_cases(
    system: str = Query("rules"),
    kind: Optional[str] = Query(None),
    verdict: Optional[str] = Query(None),
):
    p = Path("eval/results") / f"{system}_stale.jsonl"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception:
            continue
        if kind and kind != "all" and row.get("kind") != kind:
            continue
        if verdict and verdict != "all" and row.get("verdict") != verdict:
            continue
        rows.append(row)
    return rows


@app.get("/api/events")
async def stream():
    return EventSourceResponse(events.subscribe())
