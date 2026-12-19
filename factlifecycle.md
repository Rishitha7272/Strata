# FactLifecycleBench (FLB) — Specification v0.1

Evaluates whether an agent memory system keeps **the right facts, in the right state**:
updated, superseded, corrected, expired, consolidated, or kept as history.
QA accuracy alone is not enough: FLB also scores the **memory state** directly.

## 1. Case format
One JSON object per line (`data/dev.jsonl`, `data/test.jsonl`).

```json
{
  "id": "sup-001",
  "category": "supersession",
  "sessions": [
    {"day": 0,   "text": "I live in Chennai.",
     "facts": [{"fid": "f1", "text": "User lives in Chennai", "subject": "residence",
                "gold_action": "ADD"}]},
    {"day": 240, "text": "I moved to Bangalore last month.",
     "facts": [{"fid": "f2", "text": "User lives in Bangalore", "subject": "residence",
                "gold_action": "SUPERSEDE", "target": "f1"}]}
  ],
  "gold_state": [
    {"fid": "f1", "status": "historical", "valid_from_day": 0,   "valid_to_day": 210},
    {"fid": "f2", "status": "current",    "valid_from_day": 210, "valid_to_day": null}
  ],
  "probes": [
    {"day": 241, "type": "current", "question": "Where do I live?",
     "gold": "Bangalore", "stale": ["Chennai"]},
    {"day": 241, "type": "history", "question": "Where did I live before?",
     "gold": "Chennai", "stale": []}
  ]
}
```

- `facts` are the gold atomic facts. They are **given to the system** in the policy-only track
  and **hidden** in the end-to-end track.
- `target` names the existing fact a new fact acts on (SUPERSEDE, MERGE, CORRECT, NOOP, DISPUTE).

## 2. Gold actions
| Action | Meaning |
|---|---|
| `ADD` | New, unrelated fact |
| `MERGE` | Both true; combine with target |
| `SUPERSEDE` | Target was true, is no longer; keep it as history |
| `CORRECT` | Target was **never** true; must not appear as history |
| `NOOP` | Duplicate of target |
| `TENTATIVE` | Uncertain statement; store as tentative, change nothing else |
| `DISPUTE` | Conflicts with target but from a less reliable source; target stays current |
| `EXPIRE` | (maintenance) temporary fact past its end |
| `CONSOLIDATE` | (maintenance) fragments merged into one fact |

## 3. Gold statuses
`current` · `historical` · `tentative` · `disputed` · `expired` · `corrected` (never true) · `merged`

## 4. Categories
| # | Category | Tests | Typical gold |
|---|---|---|---|
| 1 | Supersession | Value changes over time | SUPERSEDE → old historical |
| 2 | Addition | Multi-valued attribute grows | MERGE / ADD, both current |
| 3 | Duplicate | Same fact restated or misspelled | NOOP |
| 4 | Correction | User fixes a wrong fact | CORRECT → old `corrected` |
| 5 | Expiration | Time-bounded fact ends | EXPIRE after end day |
| 6 | Historical retrieval | "Before / used to / in 2025" | history probes |
| 7 | Subject ambiguity | Trip vs home, hobby vs job | ADD; current fact untouched |
| 8 | Uncertainty | "I might move to London" | TENTATIVE; current fact untouched |
| 9 | Conflicting sources | "My friend thinks I work at X" vs user's own statement | DISPUTE |
| 10 | Consolidation | ≥3 fragments on one subject | CONSOLIDATE, no detail lost |

## 5. Tracks
- **End-to-end:** raw session text in, probes answered. Measures the whole system.
- **Policy-only:** gold `facts` given; the system only decides actions. Isolates memory policy
  from extraction errors.

## 6. System interface (adapter)
```
reset()
ingest(text, day)            -> list[{action, fact_text, target_text?}]   # end-to-end
ingest_facts(facts, day)     -> list[{fid, action, target_fid?}]         # policy-only
maintain(day)
answer_context(question, day) -> str                                    # memories used
state()                      -> list[{text, status}]                     # full memory dump
```

## 7. Matching system memory to gold facts
A gold fact *g* **is held** by memory item *m* if NLI entailment(m.text → g.text) ≥ 0.7
in both the cached NLI model and, when ambiguous (0.4–0.7), an LLM yes/no check.
Status is taken from the system (`active` → current, `archived` → historical, etc.).

## 8. Metrics
Let G be gold facts, S the system state after the last session.

| Metric | Definition |
|---|---|
| **Update classification acc.** | % of gold facts whose system action = gold action (policy track); also macro-F1 over actions |
| **Current fact acc.** | % of `current` probes judged CORRECT |
| **Historical retrieval acc.** | % of `history` probes judged CORRECT |
| **Stale-information error** | % of `current` probes whose answer asserts a `stale` value as current |
| **False archival rate** | gold-`current` facts held only as non-current or not held ÷ gold-`current` facts |
| **Information loss rate** | gold `current`/`historical` facts not held in any status ÷ those facts |
| **Correction leakage** | gold-`corrected` facts still held as current or historical ÷ gold-`corrected` facts |
| **Memory size / tokens** | active items; total tokens of active memory; mean tokens of retrieved context |
| **Latency / cost** | ms per ingest and per query; LLM calls and input/output tokens per session; $ at list price |

Probe answers are produced by a fixed answer model and graded by a fixed judge
(CORRECT / STALE / WRONG). Judge agreement is validated on a 100-probe human sample.

## 9. Splits and reporting
- **dev:** 50 cases (Recall's original test set, relabelled). Tuning allowed.
- **test:** 250 new cases, 25 per category. **No tuning on test.**
- Report every metric per category and overall, **mean ± std over 3 runs**.

## 10. Writing cases
- 1–4 sessions per case, 1–3 probes; natural, varied phrasing; no templates.
- Entities must not overlap with Recall's learned-policy training templates.
- Include distractor facts in about 30% of cases.
- Each case is checked by a second person; disagreements are logged and resolved.