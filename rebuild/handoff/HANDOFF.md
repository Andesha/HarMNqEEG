# HarMNqEEG rebuild handoff

You're picking up a task from an earlier session. The user has to make a small cosmetic rename inside HarMNqEEG, a compiled MATLAB tool, and ship a rebuilt version. The rename touches the MATLAB code or its output files (h5 dataset names, JSON keys, log text), so the program has to be recompiled. The exact name being changed isn't decided yet, so ask the user. Nothing has been built yet. Everything below is investigation.

The core problem: nobody published how the 2022 build was made. We reconstructed nearly all of it from the built program itself. Each fact below is marked **verified** (checked directly) or **inferred** (reasoned, not yet tested).

## Files in this folder

| File | What it is |
| --- | --- |
| `HANDOFF.md` | This document |
| `2022-build-files.txt` | Every file packed into the 2022 build, paths relative to the app root, 549 lines |
| `2022-build-manifest.xml` | The build's own `.META/manifest.xml`, MATLAB Compiler metadata |
| `count_files.py` | Prints per-folder file counts for any compiled HarMNqEEG binary. Usage: `python3 count_files.py <binary>` |
| `HarMNqEEG.sh.original` | The wrapper script from the 2022 container, extracted from `/bin/HarMNqEEG.sh` |
| `recover_spanish_folder.sh` | Downloads only the roughly 1 GB container layer holding the binary and extracts `librarys_compilada_a_integrar/` from it. Tested end to end, takes about 45 s, prints `95` on success |

## Key links

- Source: https://github.com/tperezdevelopment/HarMNqEEG, author Tania Perez Ramirez, Cuban Center for Neurosciences
- Container: `tperezdevelopment90/harmnqeeg:1.0.0` on Docker Hub. It's the only tag, pushed 2022-09-12, about 6.9 GB compressed
- CBRAIN descriptor (Boutiques): https://github.com/tperezdevelopment/cbrain_plugins/blob/main/boutiques_descriptors/HarMNqEEG.json
- Manager-facing write-up with the step-by-step process: https://claude.ai/artifact/4tsw3i2WQEc3qYu5Ug4S9h, a Claude Doc read through the Claude Docs connector. It was written before the git-history findings below, so this handoff supersedes it where they differ.

## How the 2022 build was made

### The repository

- Plain MATLAB source. There's no `.prj`, mcc script, Dockerfile, CI or `Contents.m`. The README says to use MATLAB 2021b, add the folder to the path, and call `HarMNqEEG_main`. **Verified.**
- Entry point is `HarMNqEEG_main(generate_cross_spectra, raw_data_path, subjects_metadata, typeLog, batch_correction, optional_matrix, outputFolder_path)`. Text arguments get converted with `str2num`, which is how a compiled binary receives them. **Verified.**
- `harmnqeeg_fileio/` is a vendored copy of FieldTrip's fileio with prebuilt MEX files for many platforms. **Verified.**
- All `.mat` files use Git LFS: the normative data in `data/norm/`, the example data, and `matlab.mat`. A plain clone gets 130-byte pointer files, so run `git lfs pull`. Expected real sizes in bytes, from the LFS pointers, **verified**:
  - `norm_log_gfavfa_bfvf_study.mat`: 136146486
  - `norm_riemlogm_gfavfa_bava_study.mat`: 965370257
  - `refM_riemlogm_global_1564.mat`: 159557
- The norm files load by bare filename, e.g. `load('refM_riemlogm_global_1564.mat')` in `HarMNqEEG_step2_step3_by_typeLog.m` and `norm='norm_riemlogm_gfavfa_bava_study.mat'` in `HarMNqEEG_calculate_z_scores_and_harmonize.m`. So they must sit on the deployed path, which means `-a data/norm`. That file also has commented-out `/bin/data/norm/...` paths dating from 2022-07, an earlier deployment attempt. **Verified.**

### The container

From Docker Hub image history and registry API, **verified**:

1. Ubuntu base, then `apt-get install -y unzip libxt-dev`
2. `ADD HarMNqEEG.install`, then `./HarMNqEEG.install -mode silent -agreeToLicense yes`, a MATLAB Compiler installer that bundles the runtime
3. App lands in `/usr/HarMNqEEG/application/HarMNqEEG`, symlinked to `/bin/HarMNqEEG`
4. `/bin/HarMNqEEG.sh` is added as the CLI wrapper
5. Environment: `LD_LIBRARY_PATH=:/usr/local/MATLAB/MATLAB_Runtime/v911/runtime/glnxa64:/usr/local/MATLAB/MATLAB_Runtime/v911/bin/glnxa64` and `LD_PRELOAD=/usr/local/MATLAB/MATLAB_Runtime/v911/sys/os/glnxa64/libstdc++.so.6.0.25`

Runtime v911 is R2021b. The final layer, `sha256:27cf9e83a3bec85515ada4883a128715265c8dce6d0e96561b5fdd8951ab5f76` at about 1.08 GB, holds both `/bin/HarMNqEEG.sh` and the 1 GB binary. That's why `recover_spanish_folder.sh` fetches only that layer, using an anonymous pull token from `auth.docker.io` and then the `registry-1.docker.io/v2/.../blobs/<digest>` endpoint.

### The wrapper and CBRAIN

`HarMNqEEG.sh` turns flags into the 7 positional arguments, **verified**:

```
HarMNqEEG <generate_cross_spectra> <raw_data_path> <subjects_metadata or ""> "<log> <riemlogm>" <batch_correction> "<FFT_coefs> <Mean_Age_Cross>" <outputFolder_path>
```

Flags: `--generate_cross_spectra --raw_data_path X --subjects_metadata X --log --riemlogm --batch_correction X --FFT_coefs --Mean_Age_Cross --outputFolder_path X`. Defaults are `batch_correction=0` and `outputFolder_path=$(pwd)/HarMNqEEG_Outputs`. Variables are unquoted, so paths with spaces break.

CBRAIN runs the image with Singularity. The descriptor has `"container-image": {"index": "docker://", "image": "tperezdevelopment90/harmnqeeg:1.0.0", "type": "singularity"}` and `"tool-version": "1.0.0"`. Only the author can change the descriptor and the Docker Hub repo.

### Inside the binary

A MATLAB Compiler standalone binary has its deployable archive appended as a zip. Python's `zipfile` opens the binary directly, so `zipfile.ZipFile("HarMNqEEG")` works. App files live under `fsroot/HarMNqEEG_ma/`. The `.m` files inside are encrypted, so source can't be compared. MEX and `.mat` files are stored as plain bytes. **Verified.**

Metadata from the archive, **verified**:

- MATLAB R2021b Update 4 (9.11.0.2022996), platform glnxa64, archive created 2022-09-12T00:07:08Z
- `component-name="HarMNqEEG_main"`, `need_java="1"`
- `requiredMCRProducts.txt` is `35000 35010`, `includedSupportPackages.txt` is empty, `unresolvedSymbols.txt` is empty. So no extra toolboxes or support packages are needed.
- The author's own MATLAB prefs (`fsroot/.matlab/*`) got packed in too. It's a harmless quirk.

Per-folder counts of the 2022 build, from `count_files.py`, **verified**:

| Folder | Files |
| --- | --- |
| (top level) | 14 |
| data/norm | 3 |
| derivatives_functions | 10 |
| external | 6 |
| harmnqeeg_fileio | 380 |
| harmonize | 9 |
| librarys_compilada_a_integrar | 95 |
| utility | 32 |

Every repo folder except `harmnqeeg_fileio` went in whole. `harmnqeeg_fileio` has 443 files in the repo and only 380 in the build, which points to dependency analysis picking up what's called rather than an explicit `-a`. The 63 skipped files don't matter. **Inferred.**

### The Spanish folder

`librarys_compilada_a_integrar` is Spanish for roughly "compiled libraries to integrate". It's in the build and has never been in git history.

- It holds 58 MEX files. All 58 are byte-identical to the files matched by `harmnqeeg_fileio/*.mex*` in the repo. **Verified** by md5.
- It also holds 37 `.auth` files, which appear to be generated by MATLAB Compiler for MEX files. **Inferred**, and the build's file count confirms or refutes it.
- Nothing in the code references the folder by name. **Verified.**
- To recreate it: `mkdir librarys_compilada_a_integrar && cp harmnqeeg_fileio/*.mex* librarys_compilada_a_integrar/`, which gives 58 files. Or run `recover_spanish_folder.sh` to get the original 95.

### Git history: the public code isn't exactly what was built

From a full clone, 156 commits, **verified**:

- The last commit before the build is `cc1374d`, dated 2022-09-01.
- After the build, two code files changed, both small bug fixes on 2025-07-17:
  - `18e875b` in `HarMNqEEG_calculate_bids.m`: `~empty(subFolders)` became `~isempty(subFolders)`. The old line would crash on BIDS data with `ses-*` folders.
  - `9cae360` in `HarMNqEEG_read_subjects_metadata.m`: handles a numeric `age` column, where it used to assume text with comma decimals.
  - Everything else since then is README, logo, `.gitignore` and `matlab.mat`.
- At `cc1374d`, `HarMNqEEG_main.m` line 199 is `addpath(genpath(pwd));` with the comment above saying `% ADD PATH Commented for compiled version`. It isn't commented out in any commit. Together with the uncommitted Spanish folder, this means **the author built from a local copy with uncommitted edits**, so the exact 2022 source can't be recovered. `cc1374d` is the closest we have.

## Where to run it

The plan below assumes a Linux machine with Docker and a local MATLAB install, which is how the 2022 build was made. The investigation itself ran on a workstation without `/cvmfs`, not on a cluster. If the work moves to an Alliance cluster, first read `/cvmfs/soft.computecanada.ca/custom/docs/` and any `CLAUDE.md` there. Expect three differences, none checked yet:

- No Docker. Apptainer can pull `docker://tperezdevelopment90/harmnqeeg:1.0.0` and build from it, so steps 6 and 7 become `apptainer build` and `apptainer exec`.
- MATLAB comes from modules. Check whether an R2021b module exists and whether the licence covers MATLAB Compiler.
- Compiling and running the comparison are heavy jobs, so they belong in a `salloc` job, not on a login node.

## Rebuild plan

Run it in two passes. Pass A rebuilds `cc1374d` with no rename and with only the `isdeployed` fix. If its outputs match 1.0.0, the reconstructed build is proven, and any later difference is down to your change. Pass B then applies the rename on whichever base the user picks.

Ask the user which base to use for pass B:
- **`cc1374d` plus the rename**: closest to the 2022 behaviour
- **`HEAD` plus the rename**: also picks up the two 2025 crash fixes

The comparison data probably doesn't exercise either fix. The example BIDS subject has `eeg/` directly with no `ses-*` folders, and the example metadata TSV has comma-decimal ages. Not verified.

Steps. Each one ends when its check passes. On any failed check, stop and report to the user.

1. **Machine.** Linux with Docker, git, git-lfs, python3 and hdf5-tools, plus MATLAB R2021b with MATLAB Compiler, ideally Update 4. *Done when* `ver` in MATLAB lists 9.11 and MATLAB Compiler. Licence availability is unknown and is the user's call. Newer MATLAB releases produce binaries that need a newer runtime than the v911 in the container (inferred).
2. **Source.** `git clone`, then `git checkout cc1374d` or stay on `HEAD`, then `git lfs pull`. *Done when* the three norm files match the sizes above.
3. **Spanish folder.** Recreate it as above. *Done when* it holds 58 files.
4. **Edits.** Change line 199 of `HarMNqEEG_main.m` to `if ~isdeployed, addpath(genpath(pwd)); end`. In pass B, also do the rename: grep for every occurrence across `*.m`, `HarMNqEEG.sh.original` and the descriptor JSON. *Done when* grep for the old name returns nothing.
5. **Build.** This command is **inferred** from the file list and has never been run:
   ```matlab
   mcc -m HarMNqEEG_main.m -o HarMNqEEG -d build -I harmnqeeg_fileio -a utility -a harmonize -a external -a derivatives_functions -a data/norm -a librarys_compilada_a_integrar
   ```
   *Done when* `python3 count_files.py build/HarMNqEEG` matches the table above. A few extra files in `harmnqeeg_fileio` are fine. Missing files, or a Spanish-folder count other than 95, means investigating with `diff` against `2022-build-files.txt`.
6. **Container.** Reuse the 2022 image so the runtime and environment stay identical:
   ```dockerfile
   FROM tperezdevelopment90/harmnqeeg:1.0.0
   COPY build/HarMNqEEG /usr/HarMNqEEG/application/HarMNqEEG
   RUN chmod 755 /usr/HarMNqEEG/application/HarMNqEEG
   # only if the rename touched the wrapper:
   # COPY HarMNqEEG.sh /bin/HarMNqEEG.sh
   ```
   `docker build -t harmnqeeg:1.0.1 .` Check that the container's runtime update level can run an Update 4 build: look at `/usr/local/MATLAB/MATLAB_Runtime/v911/VersionInfo.xml` inside the image. Not yet checked. *Done when* `docker run --rm harmnqeeg:1.0.1 HarMNqEEG.sh --raw_data_path /tmp` starts the runtime and fails on bad input instead of crashing on load.
7. **Compare.** Run both images on the three example datasets, mirroring `example_data/test_HarMNqEEG.m`:
   - `raw_data` with `--generate_cross_spectra --subjects_metadata /data/raw_data_table.tsv --FFT_coefs --Mean_Age_Cross`
   - `without_the_cross_spectra_generated` with `--generate_cross_spectra`
   - `with_cross_spectra_generated` with no generate flag

   Use `--log --riemlogm --batch_correction DEDAAS-NewYork_1970s` on all three. Mount `example_data` at `/data` and a results folder at `/out`. Compare with `h5diff -r` per `.h5` file and `diff -r --exclude='*.h5'` for the rest. *Done when* pass A shows no differences beyond log timestamps, and pass B shows only the rename. A subject that errors has to error the same way in both.
8. **Release.** This is the user's decision: which Docker Hub account to use, the new tag (suggested `1.0.1`, never overwrite `1.0.0`), and the descriptor update (`tool-version` and `container-image.image`). That needs the author or the CBRAIN admins. Hand back the outputs of steps 5 and 7.

## Open questions

- Which name is being renamed, and where does it appear? This decides whether the wrapper and descriptor change too.
- Does a MATLAB R2021b licence with Compiler exist for the user, through SHARCNET, the university or a loan?
- Base for pass B: `cc1374d` or `HEAD`.
- Who publishes: the original author's accounts, or a fork plus asking CBRAIN to repoint.
- Unknown local edits: the author's build machine probably had others beyond the two we can see. Pass A is the only way to detect them.

## Already done, no need to redo

- Explored the repo, the container layers, the wrapper, the descriptor and the archive inside the binary. Everything is captured above and in this folder.
- Byte-compared the Spanish folder against the repo.
- Tested `recover_spanish_folder.sh` and `count_files.py` against the 2022 build.
- Exported the session's first two turns as a public trace at https://huggingface.co/datasets/Andesha/public-share. Not relevant to the rebuild.
