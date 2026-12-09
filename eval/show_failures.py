import json
import sys

system = sys.argv[1] if len(sys.argv) > 1 else "rules"
for r in map(json.loads, open(f"eval/results/{system}_stale.jsonl")):
    if r["verdict"] == "CORRECT":
        continue
    print(f"#{r['id']} {r['kind']} {r['verdict']}  Q: {r.get('question')}  gold: {r.get('gold')}")
    for a in r.get("actions", []):
        print("   act:", a)
    print("   ctx:", (r.get("context") or "").replace("\n", "\n        "))
    print("   ans:", r.get("answer") or r.get("error"))
    print()