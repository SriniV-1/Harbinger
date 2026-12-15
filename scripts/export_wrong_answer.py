"""Export the wrong-answer study (scripts/label_study.py outputs) for the app."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

R = Path("results/labels")


def main() -> None:
    t = pd.read_csv(R / "label_study.csv")
    ci = pd.read_csv(R / "label_study_ci.csv")
    ov = pd.read_csv(R / "label_study_overlap.csv", index_col=0)["positives"].to_dict()
    out = {"overlap": {"patch_only": ov["patch"] - ov["both"], "crash_only": ov["crash"] - ov["both"],
                       "both": ov["both"], "either": ov["either"]},
           "recall": t[["definition", "model", "positives", "top1", "top5", "lines20"]].to_dict("records"),
           "ci": ci.to_dict("records")}
    Path("app/data/wrong_answer.json").write_text(json.dumps(out, indent=1))
    print(out["overlap"])


if __name__ == "__main__":
    main()
