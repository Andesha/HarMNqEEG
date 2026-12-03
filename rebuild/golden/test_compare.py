import shutil
from pathlib import Path

import h5py
import pytest

from compare import VOLATILE, compare

SUBJECT = Path(__file__).parent / "expected" / "mat" / "derivatives" / "P01"


@pytest.mark.skipif(not SUBJECT.exists(), reason="expected outputs not present")
def test_detects_perturbation_but_ignores_run_date(tmp_path: Path) -> None:
    golden, cand = tmp_path / "golden", tmp_path / "cand"
    shutil.copytree(SUBJECT, golden)
    shutil.copytree(SUBJECT, cand)
    js = next(cand.glob("*.json"))
    js.write_text(VOLATILE.sub("01-Jan-2030", js.read_text()))
    assert compare(golden, cand, 1e-9, 0.0) == []

    with h5py.File(next(cand.glob("*.h5")), "r+") as f:
        f["Raw_Log_Spectra"][0, 0] += 1e-6
    errs = compare(golden, cand, 1e-9, 0.0)
    assert len(errs) == 1 and "Raw_Log_Spectra" in errs[0]
