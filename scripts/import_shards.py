"""Move datasets built by the scale-build workflow (downloaded shard artifacts) into the cache
directories the backtests read, for the given config's language setting.

  python scripts/import_shards.py --config configs/lang_python.yaml shards/
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.pipeline import dataset_dir, load_config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    ap.add_argument("dirs", nargs="+", type=Path)
    a = ap.parse_args()
    load_config(a.config)  # sets the language setting, hence the target directories
    fdata, fgraph = dataset_dir(a.cache, "fdata"), dataset_dir(a.cache, "fgraph")
    fdata.mkdir(parents=True, exist_ok=True)
    fgraph.mkdir(parents=True, exist_ok=True)
    n = 0
    for d in a.dirs:
        for f in d.rglob("*.pkl"):
            if f.name.endswith(".graph.pkl"):
                shutil.copy2(f, fgraph / f.name.removesuffix(".graph.pkl").__add__(".pkl"))
            else:
                shutil.copy2(f, fdata / f.name)
                n += 1
    print(f"{n} project datasets -> {fdata}")


if __name__ == "__main__":
    main()
