"""Rebuild or check docs/data/phoneme.csv from the ESL phoneme data.

``docs/data/phoneme.csv`` holds 400 of the 4509 curves of the phoneme data
distributed with *The Elements of Statistical Learning* (80 per class), in
their original file order.  The random draw that selected them is not
recoverable, so the selected rows are recorded in
``docs/data/phoneme_subset_rows.txt`` (0-based row indices).

Source table: ``phoneme.data`` from the ESL website, or the ``phoneme`` data
frame of the archived R package ``ElemStatLearn`` (2015.6.26.2), exported with
``write.csv(phoneme, "phoneme_full.csv", row.names = FALSE)``.  Both have the
columns ``x.1`` ... ``x.256``, ``g`` and ``speaker`` (``phoneme.data`` also a
leading ``row.names``).

Usage::

    python scripts/phoneme_subset.py SOURCE.csv           # write docs/data/phoneme.csv
    python scripts/phoneme_subset.py SOURCE.csv --check   # exit 1 if it differs
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_REPO = Path(__file__).resolve().parent.parent
_ROWS = _REPO / "docs" / "data" / "phoneme_subset_rows.txt"
_OUT = _REPO / "docs" / "data" / "phoneme.csv"


def build(source: Path) -> pd.DataFrame:
    full = pd.read_csv(source)
    if len(full) != 4509:
        raise ValueError(f"expected 4509 rows in {source}, got {len(full)}")
    rows = np.loadtxt(_ROWS, dtype=int, comments="#")
    sub = full.iloc[rows]
    cols = {"phoneme": sub["g"].to_numpy()}
    cols.update({f"f{i:03d}": sub[f"x.{i}"].to_numpy() for i in range(1, 257)})
    return pd.DataFrame(cols)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    new = build(args.source)
    if args.check:
        old = pd.read_csv(_OUT)
        same = (
            list(old.columns) == list(new.columns)
            and (old["phoneme"].to_numpy() == new["phoneme"].to_numpy()).all()
            and np.array_equal(old.iloc[:, 1:].to_numpy(), new.iloc[:, 1:].to_numpy())
        )
        print("phoneme_subset: OK (matches)" if same else "phoneme_subset: DIFFERS")
        return 0 if same else 1
    new.to_csv(_OUT, index=False)
    print(f"Written {_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
