import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.ensemble import GradientBoostingClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import classification_report  # noqa: E402
from sklearn.model_selection import StratifiedKFold, cross_val_predict  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from features import FEATURE_ORDER  # noqa: E402
from policy_learned import CUE_ORDER, MODEL_PATH  # noqa: E402

HERE = Path(__file__).parent
COLS = FEATURE_ORDER + CUE_ORDER

rows = list(csv.DictReader(open(HERE / "dataset.csv")))
X = np.array([[float(r[c]) for c in COLS] for r in rows])
y = np.array([r["label"] for r in rows])
groups = [r["group"] for r in rows]

models = {
    "logreg": make_pipeline(StandardScaler(),
                            LogisticRegression(max_iter=2000, class_weight="balanced")),
    "gboost": GradientBoostingClassifier(random_state=7),
}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=7)

best = None
for name, m in models.items():
    pred = cross_val_predict(m, X, y, cv=cv)
    acc = (pred == y).mean()
    print(f"\n=== {name}: 5-fold CV accuracy {acc:.3f} ===")
    print(classification_report(y, pred, digits=3))
    by = defaultdict(list)
    for g, p, t in zip(groups, pred, y):
        by[g].append(p == t)
    print("per group:", {g: round(float(np.mean(v)), 3) for g, v in sorted(by.items())})
    if best is None or acc > best[1]:
        best = (name, acc, m)

name, acc, m = best
m.fit(X, y)
joblib.dump({"model": m, "columns": COLS, "name": name, "cv_acc": float(acc)}, MODEL_PATH)

if name == "gboost":
    imp = sorted(zip(COLS, m.feature_importances_), key=lambda t: -t[1])[:8]
    print("\nTop features:", [(c, round(float(v), 3)) for c, v in imp])
print(f"\nSaved {name} (CV {acc:.3f}) → {MODEL_PATH}")
print("Step 12b OK")