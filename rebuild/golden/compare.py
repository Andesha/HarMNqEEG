"""Compare a HarMNqEEG output tree against the golden outputs.

Usage: uv run compare.py expected <candidate_dir> [--rtol R] [--atol A]

.h5 files: same datasets, shapes, dtypes and attributes; values within tolerance.
Everything else (json, logs, stdout): exact text match after masking run dates.
Exits 1 on any difference.
"""

import argparse
import re
import sys
from pathlib import Path

import h5py
import numpy as np

# The JSON sidecar stamps the run date, e.g. "creation_date": "03-Dec-2026".
VOLATILE = re.compile(r"\d{2}-[A-Z][a-z]{2}-\d{4}")


def h5_items(f: h5py.File) -> dict[str, h5py.Dataset | h5py.Group]:
    items = {"/": f}
    f.visititems(lambda name, obj: items.__setitem__(name, obj))
    return items


def same_value(a, b, rtol: float, atol: float) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.dtype != b.dtype:
        return False
    if a.dtype.kind in "fc":
        return np.allclose(a, b, rtol=rtol, atol=atol, equal_nan=True)
    if isinstance(a.flat[0] if a.size else None, (str, bytes)):
        return VOLATILE.sub("", str(a.tolist())) == VOLATILE.sub("", str(b.tolist()))
    return np.array_equal(a, b)


def diff_h5(ga: Path, cb: Path, rtol: float, atol: float) -> list[str]:
    errs = []
    with h5py.File(ga) as fa, h5py.File(cb) as fb:
        ia, ib = h5_items(fa), h5_items(fb)
        for name in sorted(ia.keys() ^ ib.keys()):
            errs.append(f"only in {'golden' if name in ia else 'candidate'}: {name}")
        for name in sorted(ia.keys() & ib.keys()):
            a, b = ia[name], ib[name]
            for k in sorted(a.attrs.keys() ^ b.attrs.keys()):
                errs.append(f"{name}: attr {k} only in one side")
            for k in sorted(a.attrs.keys() & b.attrs.keys()):
                if not same_value(a.attrs[k], b.attrs[k], rtol, atol):
                    errs.append(f"{name}: attr {k} differs")
            if isinstance(a, h5py.Dataset):
                x, y = a[()], b[()]
                if not same_value(x, y, rtol, atol):
                    detail = f"{x.shape}/{x.dtype} vs {y.shape}/{y.dtype}"
                    if x.shape == y.shape and x.dtype.kind in "fc":
                        detail = f"max abs diff {np.nanmax(np.abs(x - y)):.3e}"
                    errs.append(f"{name}: data differs ({detail})")
    return errs


def compare(golden: Path, cand: Path, rtol: float, atol: float) -> list[str]:
    ga = {p.relative_to(golden) for p in golden.rglob("*") if p.is_file()}
    cb = {p.relative_to(cand) for p in cand.rglob("*") if p.is_file()}
    errs = [
        f"only in {'golden' if p in ga else 'candidate'}: {p}" for p in sorted(ga ^ cb)
    ]
    for rel in sorted(ga & cb):
        a, b = golden / rel, cand / rel
        if rel.suffix == ".h5":
            errs += [f"{rel}: {e}" for e in diff_h5(a, b, rtol, atol)]
        elif VOLATILE.sub("", a.read_text(errors="replace")) != VOLATILE.sub(
            "", b.read_text(errors="replace")
        ):
            errs.append(f"{rel}: text differs")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("golden", type=Path)
    ap.add_argument("candidate", type=Path)
    ap.add_argument("--rtol", type=float, default=1e-9)
    ap.add_argument("--atol", type=float, default=0.0)
    args = ap.parse_args()
    errs = compare(args.golden, args.candidate, args.rtol, args.atol)
    print("\n".join(errs) if errs else "MATCH")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
