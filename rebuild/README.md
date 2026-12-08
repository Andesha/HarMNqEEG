# Building the HarMNqEEG container

How to compile HarMNqEEG from this repository, package it as a container image, check
it against the golden test set, and publish it. CBRAIN currently runs the original
author's `tperezdevelopment90/harmnqeeg:1.0.0` (mirrored unchanged as
`tk11br/harmnqeeg:1.0.0`). The next version is `1.1.0`.

Everything the image needs is in this repo: the MATLAB source, the norm data (Git LFS),
the wrapper script `HarMNqEEG.sh` and the `Dockerfile`. The image is built on MathWorks'
official MATLAB Runtime image, so no older HarMNqEEG image is involved.

**Status (2026-12-08):** builds, and its outputs on the golden set are bit-identical to
`1.1.0`, which matches `1.0.0` except for five metadata fields. Compared to `1.0.0`,
`1.1.0` adds:

- Two upstream fixes: `18e875b` (BIDS subjects with `ses-*` folders no longer crash)
  and `9cae360` (numeric `age` column accepted in the metadata file).
- New maintainer metadata (`6b29bad`): five output fields change (`Software_Url`,
  `Software_Version`, `Cbrain_Software_Author`, `Maintainer`, and the `Storage` URL),
  and three `utility/` functions lose their `_by_tperezdevelopment` suffix.
- The compiled app no longer breaks when started from a folder containing the MATLAB
  Runtime cache (`HarMNqEEG_main.m` skips `addpath(genpath(pwd))` when deployed).

Nothing is published yet; see [step 5](#5-publish).

## Contents

| Path | What |
| --- | --- |
| `build.sh` | Git ref → staged source → compiled binary → container image → smoke test |
| `Dockerfile` | MathWorks' R2021b runtime image plus the binary and wrapper |
| `HarMNqEEG.sh` | The container's entry script, which turns `--flags` into the binary's arguments. Unchanged from the 2022 image |
| `golden/` | Golden test set tooling (uv project). Its data folders are not in git |
| `handoff/` | History: how the undocumented 2022 build was reconstructed |
| `harmnqeeg-rebuild-and-golden-set-2026-12-03.jsonl` | Redacted Claude Code session trace of that reconstruction, also on [Hugging Face](https://huggingface.co/datasets/Andesha/public-share) |

## 1. Prerequisites

- Linux x86_64 with Docker, git, git-lfs and [uv](https://docs.astral.sh/uv/)
- **MATLAB R2021b** with **MATLAB Compiler**. No toolboxes are needed. Verified with
  Update 8. The runtime release has to match, so stay on R2021b.
- `matlab` on `PATH`. Check with `matlab -batch ver`.
- About 25 GB free disk. The runtime image is 13.7 GB unpacked.

## 2. Get the source

```bash
git clone git@github.com:Andesha/HarMNqEEG.git && cd HarMNqEEG
git lfs install && git lfs pull      # norm data: ~1.1 GB, stored in Git LFS
```

## 3. Build

```bash
rebuild/build.sh main harmnqeeg:1.1.0
```

Takes about 3 minutes, plus the first pull of the runtime image (4.1 GB). It stops
at the first failure:

1. **Stage the source** with `git archive <ref>` into `rebuild/work/<ref>/`, so the
   build never touches your checkout. It then checks that the norm files are real
   data, not LFS pointer files.
2. **Compile:**
   ```matlab
   mcc -m HarMNqEEG_main.m -o HarMNqEEG -d build -a harmnqeeg_fileio -a utility ...
       -a harmonize -a external -a derivatives_functions -a data/norm
   ```
   `harmnqeeg_fileio` is added whole because FieldTrip calls its readers and MEX
   files by name, which dependency analysis can't see.
3. **Build the image** from `Dockerfile`: `containers.mathworks.com/matlab-runtime:r2021b`
   (Runtime Update 7, Ubuntu 18.04), plus `HarMNqEEG` and `HarMNqEEG.sh` in
   `/usr/local/bin`. The image sets `AGREE_TO_MATLAB_RUNTIME_LICENSE=yes`, which
   MathWorks' image requires; the 2022 image accepted the same license at install.
4. **Smoke test:** the binary must load in the runtime and reject a nonexistent
   input path.

To build uncommitted changes without committing, pass a snapshot of your working tree
as the ref: `rebuild/build.sh "$(git stash create)" harmnqeeg:dev`. New files must be
tracked (`git add`) to be included.

## 4. Verify

### Golden test set

Runs the new image over 10 subjects through two input paths and compares
against the outputs of `1.1.0`:

```bash
cd rebuild/golden
./run_tool.sh harmnqeeg:1.1.0 /tmp/candidate      # about 6 minutes
uv run compare.py expected /tmp/candidate --rtol 0 --atol 0
```

Expect `MATCH`. The tool is deterministic: two runs match at zero tolerance, so
any difference comes from the change. The comparison masks the run date in the JSON
sidecar and ignores raw HDF5 bytes, which differ between identical runs; it checks
every dataset, attribute, JSON field and log line. Generate `expected/` and run the
comparison on the same machine. Untested, but MATLAB's math libraries can take different
code paths on different CPUs, so results from another machine may differ in the last
few digits.

`inputs/` and `expected/` are not in git; Face13 isn't public. To recreate them:

```bash
uv run make_inputs.py /path/to/Face13 inputs                       # needs the Face13 dataset
./run_tool.sh harmnqeeg:1.1.0 expected                             # build it first (step 3)
```

The previous `expected/`, from `1.0.0`, is kept locally as `expected-1.0.0/`. To check a
build against `1.0.0` instead, compare against that folder and expect differences in
the five metadata fields only.

Input recipe, from `make_inputs.py`: for each subject P01–P10, run `IC_trn_PXX_F_1.bdf`;
average reference over the 128 scalp channels, 0.5 Hz high-pass, resample to 200 Hz.
Then keep the 19 BioSemi electrodes nearest the 10-20 sites, at most 9.6° away, and the
first 60 epochs of 2.56 s. The same data is written as `.mat` structs and as BIDS EDF
plus `metadata.tsv`, which exercises the FieldTrip reader. Metadata is the same
placeholder for every subject (age 21.5, Canada, BioSemi, Average reference). Face13 is
task data, so the z-scores mean nothing clinically. This set tests reproducibility only.

Flags on every run: `--generate_cross_spectra --log --riemlogm
--batch_correction DEDAAS-NewYork_1970s --FFT_coefs --Mean_Age_Cross`.

### The `ses-*` fix (18e875b)

The golden set can't cover this fix, because `1.0.0` crashes on it. Check it by hand:
put one subject in a session folder and confirm the output matches the same subject
without sessions.

```bash
mkdir -p /tmp/ses/in/bids/sub-P01/ses-01/eeg /tmp/ses/out
cp inputs/bids/sub-P01/eeg/*.edf /tmp/ses/in/bids/sub-P01/ses-01/eeg/ && cp inputs/metadata.tsv /tmp/ses/in/
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v /tmp/ses/in:/data:ro -v /tmp/ses/out:/out \
  harmnqeeg:1.1.0 HarMNqEEG.sh --generate_cross_spectra --raw_data_path /data/bids \
  --subjects_metadata /data/metadata.tsv --log --riemlogm --batch_correction DEDAAS-NewYork_1970s \
  --FFT_coefs --Mean_Age_Cross --outputFolder_path /out
uv run python -c "from pathlib import Path; from compare import diff_h5; \
  print(diff_h5(Path('expected/bids/derivatives/sub-P01/eeg/HarMNqeeg_derivatives_sub-P01_task-face_eeg.h5'), \
  Path('/tmp/ses/out/derivatives/sub-P01/ses-01/eeg/HarMNqeeg_derivatives_sub-P01_task-face_eeg.h5'), 0, 0) or 'MATCH')"
```

Expect `MATCH`. `1.0.0` fails here with an error at `HarMNqEEG_calculate_bids.m` line 9.

## 5. Publish

Not done yet.

- **Docker Hub repository:** `tk11br/harmnqeeg`. `tperezdevelopment90/harmnqeeg`
  belongs to the original author.
- **Tag:** `1.1.0`. Never overwrite `1.0.0`.
- **CBRAIN descriptor:** [Andesha/harmnqeeg-cbrain](https://github.com/Andesha/harmnqeeg-cbrain),
  already set to `1.1.0` and `tk11br/harmnqeeg:1.1.0`. CBRAIN still runs the original
  author's descriptor until the admins install this package instead.

```bash
docker tag harmnqeeg:1.1.0 tk11br/harmnqeeg:1.1.0
docker push tk11br/harmnqeeg:1.1.0
```

CBRAIN runs the image through Singularity (`docker://` index). That path hasn't been
tested for the new image. The descriptor has been run through Boutiques with Docker
(`bosh exec launch`), and its outputs matched the golden set.

## History

The 2022 build process was never published. [`handoff/`](handoff/HANDOFF.md) records
how it was reconstructed from the 2022 image. That reconstruction reproduced `1.0.0`
bit for bit by layering a new binary onto the 2022 image. This build replaced it: the
image no longer starts from the 2022 one, and its outputs are still bit-identical.

## Known issues, not fixed

- `HarMNqEEG_read_data_fileio.m` renames `P7→T3, P8→T4, T7→T5, T8→T6`. The standard
  equivalences are T3=T7, T4=T8, T5=P7, T6=P8, so data with modern names gets its
  temporal channels mislabelled. The golden inputs use T3–T6 names directly to avoid it.
  ([#1](https://github.com/Andesha/HarMNqEEG/issues/1))
- `HarMNqEEG.sh` doesn't quote its variables, so paths with spaces break.
  ([#2](https://github.com/Andesha/HarMNqEEG/issues/2))
