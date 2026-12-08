# Rebuilding the HarMNqEEG container

How to compile HarMNqEEG from this repository and publish a new version of the
container that CBRAIN runs, `tperezdevelopment90/harmnqeeg:1.0.0` (mirrored unchanged as
`tk11br/harmnqeeg:1.0.0`). The next version is `1.1.0`.

The 2022 build process was never published. It was reconstructed from the built
binary (see [`handoff/HANDOFF.md`](handoff/HANDOFF.md)) and then verified. The process
below reproduces the 2022 build: the binary packs exactly the same 549 files, and its
outputs on the golden test set are bit-identical to `1.0.0`.

**Status (2026-12-08):** `main` builds `1.1.0` and verifies. Compared to `1.0.0` it adds:

- Two upstream fixes: `18e875b` (BIDS subjects with `ses-*` folders no longer crash)
  and `9cae360` (numeric `age` column accepted in the metadata file).
- New maintainer metadata (`6b29bad`): five output fields change (`Software_Url`,
  `Software_Version`, `Cbrain_Software_Author`, `Maintainer`, and the `Storage` URL),
  and three `utility/` functions lose their `_by_tperezdevelopment` suffix.

On the golden set, `1.1.0` matches `1.0.0` exactly except for those five fields. The
golden `expected/` outputs now come from `1.1.0`. Nothing is published yet; see
[step 5](#5-publish).

## Contents

| Path | What |
| --- | --- |
| `build.sh` | Git ref → staged source → compiled binary → container image, with checks |
| `check_build.py` | Checks a build against `build-files.txt` and the required runtime products |
| `build-files.txt` | Files the binary must pack: the 2022 list with the `1.1.0` renames |
| `Dockerfile` | Layers the new binary onto the 2022 image |
| `golden/` | Golden test set tooling (uv project). Its data folders are not in git |
| `handoff/` | The investigation handoff that started this work, plus its supporting files |
| `harmnqeeg-rebuild-and-golden-set-2026-12-03.jsonl` | Redacted Claude Code session trace of the work that produced this folder, also on [Hugging Face](https://huggingface.co/datasets/Andesha/public-share) |

## 1. Prerequisites

- Linux x86_64 with Docker, git, git-lfs, python3 and [uv](https://docs.astral.sh/uv/)
- **MATLAB R2021b** with **MATLAB Compiler**. No toolboxes are needed; the 2022 binary
  requires only the core runtime. Verified with Update 8, while the container runtime
  is Update 4. A newer MATLAB release would need a newer runtime than the container
  has, so stay on R2021b.
- `matlab` on `PATH`. Check with `matlab -batch ver`.
- About 25 GB free disk: the 2022 image is 15.5 GB unpacked.

## 2. Get the source

```bash
git clone git@github.com:Andesha/HarMNqEEG.git && cd HarMNqEEG
git lfs install && git lfs pull      # norm data: ~1.1 GB, stored in Git LFS
docker pull tk11br/harmnqeeg:1.0.0
```

## 3. Build

```bash
rebuild/build.sh main harmnqeeg:1.1.0
```

Takes about 2 minutes. It stops at the first failed check. Each step, and why:

1. **Stage the source.** `git archive <ref>` into `rebuild/work/<ref>/`, so the
   build edits never touch your checkout. It then checks the three norm files'
   sizes: a plain clone without `git lfs pull` has 130-byte pointer files instead.
2. **Move the FieldTrip MEX files** from `harmnqeeg_fileio/` to
   `librarys_compilada_a_integrar/` (58 files). The 2022 binary had them only there.
   This folder was never in git, but the 2022 binary shows it, and its MEX files are
   byte-identical to the repo's.
3. **Guard `addpath(genpath(pwd))`** in `HarMNqEEG_main.m` with `if ~isdeployed`.
   In a compiled app, when the working directory contains the MATLAB Runtime cache,
   this line puts encrypted `.m` files on the path and every function call fails with
   "Undefined function". The 2022 binary has this bug; CBRAIN avoids it only because
   it runs from a task directory.
4. **Compile:**
   ```matlab
   mcc -m HarMNqEEG_main.m -o HarMNqEEG -d build -a harmnqeeg_fileio/*.m -a utility -a harmonize ...
       -a external -a derivatives_functions -a data/norm -a librarys_compilada_a_integrar
   ```
   `harmnqeeg_fileio/*.m` is added explicitly: the 2022 build packed all 380 `.m`
   files from it. `mcc -d` needs the output folder to exist already.
5. **Check the build** with `check_build.py`: the packed file list must equal
   `build-files.txt`, and `requiredMCRProducts.txt` must be
   `35000 35010`. If a toolbox leaks in through dependency analysis, that list grows.
   A deliberate change that adds or removes `.m` files will fail this check; review
   the diff it prints, then update `build-files.txt`.
6. **Build the image** from `Dockerfile`: the 2022 image with only the binary replaced.
   That keeps the OS, runtime, wrapper script `/bin/HarMNqEEG.sh` and environment
   identical.
7. **Smoke test:** the binary must load in the container's runtime and reject a
   nonexistent input path.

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
any difference comes from the build. The comparison masks the run date in the JSON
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
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -w /out -v /tmp/ses/in:/data:ro -v /tmp/ses/out:/out \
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
- **CBRAIN descriptor (still open).** In
  [`cbrain_plugins/boutiques_descriptors/HarMNqEEG.json`](https://github.com/tperezdevelopment/cbrain_plugins/blob/main/boutiques_descriptors/HarMNqEEG.json),
  update `tool-version` and `container-image.image`. Only the author or the CBRAIN
  admins can change it.

```bash
docker tag harmnqeeg:1.1.0 tk11br/harmnqeeg:1.1.0
docker push tk11br/harmnqeeg:1.1.0
```

CBRAIN runs the image through Singularity (`docker://` index). That path hasn't been
tested for the new image. Because the image only swaps one file in the 2022 image,
it should behave the same.

## What "same as 2022" means

- **Identical:** every image layer but the last; the packed file list (apart from the
  three `1.1.0` renames); all 61 unencrypted packed files (58 MEX, 3 norm `.mat`); and
  the outputs on the golden set (apart from the five `1.1.0` metadata fields).
- **Different bytes, unavoidably:** all `.m` and `.auth` files in the binary. MATLAB
  Compiler encrypts and signs them per build, so even unchanged source differs. The
  build also used Update 8 where 2022 used Update 4, and it lacks the original author's
  MATLAB preference files, which ended up in the 2022 archive by accident.

## Corrections to the handoff

The handoff was written before any build was attempted. Where it differs, this README wins:

- Handoff step 5's inferred `mcc` command, with `-I harmnqeeg_fileio` and the MEX files
  *copied*, packs 227 fileio files plus extra MEX files, not 380. The working
  recipe is `-a harmnqeeg_fileio/*.m` with the MEX files *moved*.
- Its guess that the Spanish folder's 37 `.auth` files are generated by the compiler
  is confirmed: 58 MEX files in, 95 files packed.
- The container's runtime is R2021b Update 4 (`VersionInfo.xml`), the same as the 2022 build.

## Known issues, not fixed

- `HarMNqEEG_read_data_fileio.m` renames `P7→T3, P8→T4, T7→T5, T8→T6`. The standard
  equivalences are T3=T7, T4=T8, T5=P7, T6=P8, so data with modern names gets its
  temporal channels mislabelled. The golden inputs use T3–T6 names directly to avoid it.
  ([#1](https://github.com/Andesha/HarMNqEEG/issues/1))
- `HarMNqEEG.sh` doesn't quote its variables, so paths with spaces break.
  ([#2](https://github.com/Andesha/HarMNqEEG/issues/2))
- The rename that prompted the handoff is deferred.
