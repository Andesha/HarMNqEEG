"""Check a compiled HarMNqEEG build directory against the 2022 build.

Usage: python3 -I check_build.py <build_dir>

Passes when the binary packs exactly the files in build-files.txt (the 2022 list in
handoff/2022-build-files.txt, with the three utility/ renames from 1.1.0)
and requiredMCRProducts.txt names only the core runtime (35000 35010), i.e. no
toolbox leaked in. Exits 1 otherwise.
"""

import sys
import zipfile
from pathlib import Path

EXPECTED_FILES = Path(__file__).parent / "build-files.txt"
EXPECTED_PRODUCTS = ["35000", "35010"]


def packed_files(binary: Path) -> set[str]:
    # App files sit at fsroot/<component>/...; skip compiler metadata and MATLAB prefs.
    out = set()
    for name in zipfile.ZipFile(binary).namelist():
        parts = name.split("/")
        if parts[0] == "fsroot" and len(parts) > 2 and parts[1] not in (".META", ".matlab", "toolbox") and not name.endswith("/"):
            out.add("/".join(parts[2:]))
    return out


def main(build: Path) -> int:
    errors = []
    products = (build / "requiredMCRProducts.txt").read_text().split()
    if products != EXPECTED_PRODUCTS:
        errors.append(f"requiredMCRProducts: {products}, expected {EXPECTED_PRODUCTS}")
    expected = {line.strip() for line in EXPECTED_FILES.read_text().splitlines() if line.strip()}
    packed = packed_files(build / "HarMNqEEG")
    errors += [f"missing: {f}" for f in sorted(expected - packed)]
    errors += [f"extra: {f}" for f in sorted(packed - expected)]
    print("\n".join(errors) if errors else f"OK: {len(packed)} files match the 2022 build, runtime products {products}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
