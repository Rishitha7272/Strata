# Recall: a self-updating long-term memory layer for AI agents

Most AI memory is a notebook that only grows. **Recall keeps itself current.**
For every new fact it decides whether to **retain, update, archive, consolidate, or forget**,
so assistants stop answering with outdated facts while still remembering what *used to* be true.
It is exposed over **MCP**, so Claude, GPT, or any agent can share one memory.

![demo](docs/demo.gif)

> Tell Claude *"I moved to Bangalore"*, then ask GPT *"Where do I live?"* → **Bangalore**.
> Ask *"Where did I live before?"* → **Chennai** (from the archive, with dates).

---

## Results

**50 hand-written cases** (20 current · 10 before · 8 expired · 7 merged · 5 duplicate) plus a
**LoCoMo subset** (1 conversation, 3 sessions). All systems use the **same extractor, answer model
(`gpt-oss-120b`), and judge (`gpt-oss-20b`)**. Only the memory policy differs.

| System | QA % | Current % | Stale err % ↓ | Temporal % | Expired % | Merged % | Dup % | Mem size ↓ | Remember ms ↓ | LoCoMo QA % |
|---|---|---|---|---|---|---|---|---|---|---|
| Naive vector store (add-only) | 40.0 | 25.0 | 15.0 | 10.0 | 25.0 | 100 | 100 | 2.14 | 3416 | 21.1 |
| **Recall: rules + LLM tie-break** | **98.0** | **100** | **0** | **90.0** | **100** | **100** | **100** | 1.16 | 3842 | **26.3** |
| Recall: LLM policy | 98.0 | 100 | 0 | 90.0 | 100 | 100 | 100 | 1.30 | 4330 | – |
| Recall: learned policy (no LLM decisions) | 96.0 | 95.0 | 0 | 90.0 | 100 | 100 | 100 | **1.10** | **3111** | – |

**What the numbers say**
- **The naive store gets current facts right only 25% of the time.** Shown "lives in Chennai" and
  "lives in Bangalore" with no dates, it either answers with the stale value (15%) or says *"I don't know"*.
- **Recall answers current facts correctly 100% of the time**, with **0% stale answers**, and still
  answers "before" questions from the archive. It also keeps **about half as many memories**.
- **Rules + LLM tie-break matches the full LLM policy** (98%) with **~11% fewer memories and ~11% lower
  latency**, because the LLM is only asked about ambiguous conflicts.
- **The learned policy** makes **no LLM calls for decisions**, is the fastest and smallest, and loses
  only 2 points.
- **On LoCoMo** (general long-conversation QA), Recall does not hurt and scores slightly higher than naive.

*Scores vary by a few points between runs because gpt-oss is not fully deterministic.*

### Ablations: every component earns its place
12 targeted cases (1 case = 8.3 pts), rules policy, one capability switched off at a time.

| Switched off | QA % | Current % | Temporal % | Mem size | Δ QA |
|---|---|---|---|---|---|
| — (full system) | 100 | 100 | 100 | 1.25 | — |
| Archive → keep both active | 83.3 | 50.0 | 100 | 1.83 | −16.7 |
| Archive → **delete** old (like most memory tools) | 83.3 | 100 | **0** | 1.08 | −16.7 |
| Temporal recall (never search the archive) | 83.3 | 100 | **0** | 1.25 | −16.7 |
| LLM tie-break | 83.3 | 50.0 | 100 | 1.25 | −16.7 |
| Update / merge | 91.7 | 75.0 | 100 | 1.50 | −8.3 |
| Duplicate check | 100 | 100 | 100 | 1.42 | 0 |
| Expiry | 100 | 100 | 100 | 1.33 | 0 |

- **Deleting old facts fixes stale answers but destroys history** (temporal 0%). **Archiving keeps both.**
- Duplicate check and expiry don't change accuracy here but keep the store **lean**. Expiry is also
  masked because recall shows each temporary fact's "until" date, which the answer model can reason over.

---

## How it works

```
                ┌──────────────────── MCP Server ────────────────────┐
 Claude / GPT ──► remember()   recall()   forget()   history()        │
                └───────┬──────────────────▲─────────────────────────┘
                        ▼                  │
              1. Fact extractor (LLM)   6. Retriever (active; + archive
                        ▼                  │   for "before / used to" queries)
              2. Related-memory finder     │
                 (vector top-k + same subject)
                        ▼                  │
              3. Contradiction check (NLI, both directions)
                        ▼                  │
              4. Feature builder           │
                        ▼                  │
              5. Memory policy ──► Executor ──► Memory store
                 rules + LLM tie-break │    ├ SQLite   (source of truth, archive,
                 | LLM | learned       │    │           valid_from / valid_to, audit log)
                                       │    └ ChromaDB (vectors, same ids)
              7. Maintenance: expire · consolidate · forget stale
```

| Action | When | Example |
|---|---|---|
| **Retain** | New fact, nothing related | "I live in Chennai" |
| **Update** | Same subject, both true | Buddy + Scout → "two dogs, Buddy and Scout" |
| **Archive** | New fact replaces old (kept with dates) | Chennai → Bangalore |
| **Consolidate** | ≥4 fragments in a subject, merge checked by NLI | food likes / dislikes → one fact |
| **Forget** | Temporary fact expired, or unused + low confidence | "busy with exams this week" |

**Design choices**
- **Two stores, one id.** SQLite is the source of truth; Chroma holds vectors. Vector updates
  are applied after the SQLite write, with compensating undo on failure. This is best-effort,
  not a cross-database transaction: a crash mid-write can leave the stores out of sync, and
  `VectorIndex.rebuild_from(store)` repairs any drift. An outbox with retries is on the roadmap.
- **Archive, don't delete.** Old facts keep `valid_from` / `valid_to`; "before" questions still work.
- **Time is injected** (`now` is a parameter), so tests jump from Day 0 to Day 240 instantly.
- **Every action is audited**: *"ARCHIVE m_3f2a: replaced by new residence fact (contra 0.99)"*.
- **NLI can't tell "replace" from "add"** ("dog Buddy" vs "dog Scout" scores 0.99 contradiction).
  Ambiguous same-subject pairs go to a small LLM check that sees both facts **and the user's words**.

### The learned policy
- **Data:** 780 synthetic (old fact, new fact, user message) pairs from templates (replace, add,
  duplicate, negation, separate, unrelated, temporary vs stable), with noisy cue words so the model
  can't shortcut. Features come from the real pipeline (embeddings, NLI, metadata) plus 3 text cues.
- **Model:** gradient boosting, 5-fold CV **95.3%**; top features: similarity, the extractor's
  "replaces" flag, and "add" cue words.
- **Lesson:** the first version scored **99.9% CV but 86% on real cases**. Its synthetic data was too
  clean. Adding hard negatives and cue noise **lowered CV and raised real accuracy to 96%**.

---

## Quick start

```bash
git clone https://github.com/Rishitha7272/Strata.git && cd Strata
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add a Groq (or any OpenAI-compatible) API key
python -m pytest test_actions.py -q
```

**Use it from Claude Code**: create `.mcp.json` in the project folder:
```json
{ "mcpServers": { "recall": {
    "command": "/absolute/path/to/python",
    "args": ["/absolute/path/to/Strata/mcp_server.py"] } } }
```
Then: *"Use the recall tool to remember: I live in Pune and work at TCS."*

**Use it from GPT (same memory)**
```bash
python demo_gpt_client.py "Where do I live and where do I work?"
```

**Reproduce the results**
```bash
curl -L https://raw.githubusercontent.com/snap-research/locomo/main/data/locomo10.json -o eval/locomo10.json
python eval/run_eval.py --systems naive rules llm learned
python eval/run_eval.py --systems naive rules --locomo --sessions 3
python eval/show_failures.py rules
python learn/build_dataset.py && python learn/train.py
python eval/ablations.py --ids 1 3 13 14 21 29 31 37 40 41 46 50
```

## Project structure

| File | Role |
|---|---|
| `store.py` | SQLite memories + audit log, transactions |
| `vector_index.py` | ChromaDB index synced with SQLite |
| `extractor.py` | LLM → typed atomic facts with dates, expiry, "replaces" flag |
| `contradiction.py` | Related-memory finder + bidirectional NLI |
| `features.py` | Feature vector per (new fact, old memory) pair |
| `policy_rules.py` | Rules + LLM tie-break policy |
| `policy_llm.py` | Full LLM policy |
| `policy_learned.py` | Learned policy (no LLM decisions) |
| `executor.py` | Applies actions with cross-store rollback |
| `retriever.py` | Temporal-intent-aware retrieval with dated labels |
| `maintenance.py` | Expire, consolidate (NLI-checked), forget stale |
| `memory.py` | `Recall` class: single entry point, supports ablations |
| `mcp_server.py` | MCP tools: remember, recall, forget, history |
| `demo_gpt_client.py` | GPT client sharing the same memory |
| `baseline_naive.py` · `baseline_mem0.py` | Baselines |
| `learn/` | Synthetic dataset, training, saved model |
| `eval/` | Test set, LoCoMo loader, runner, judge, ablations, results |

## Limitations
- **Small, hand-written test set** (50 cases), graded by an LLM judge; ablations on 12 cases;
  LoCoMo on a small subset (1 conversation, 3 sessions).
- **Extractor misses** some short statements ("My phone is an iPhone 12"). This is the one failure
  shared by every policy.
- **Learned policy** can pick the wrong target when one message both adds and negates facts.
- **Mem0 baseline pending**: its extraction prompt (~8K tokens) exceeds the free-tier rate limit
  (8K tokens/min); the code is ready in `baseline_mem0.py`.
- Each MCP client runs its own server process; two **long-running** writers can see stale vectors.
  A shared HTTP MCP server would fix this.
- Latency includes remote LLM calls and depends on provider rate limits.

## Roadmap
- Web UI: chat playground with live memory actions, memory explorer, timeline, eval dashboard
- Mem0 row on a higher-quota API
- GRPO-trained policy on a small model (needs a GPU)
- Shared HTTP MCP server for concurrent clients

## Acknowledgements
LoCoMo dataset by Snap Research (CC BY-NC 4.0), downloaded separately and not redistributed here.

## Web UI (Backend + Frontend)

### Backend (`api.py`)
```bash
pip install fastapi uvicorn sse-starlette
uvicorn api:app --reload --port 8000
```

### Frontend (`web/`)
```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3000` (or the port printed by `npm run dev`). Next.js rewrites `/api/*` to `http://localhost:8000/api/*`.

## Web UI (Backend + Frontend)

### Backend (`api.py`)
```bash
pip install fastapi uvicorn sse-starlette
uvicorn api:app --reload --port 8000
```

### Frontend (`web/`)
```bash
cd web
npm install
npm run dev
```

Open `http://localhost:3000` (or the port printed by `npm run dev`). Next.js rewrites `/api/*` to `http://localhost:8000/api/*`.
