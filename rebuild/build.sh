#!/usr/bin/env bash
# Compile HarMNqEEG from a git ref and package it as a container image.
# Usage: rebuild/build.sh <git-ref> <image-tag>
#   rebuild/build.sh main harmnqeeg:1.1.0
# Needs: MATLAB R2021b + MATLAB Compiler on PATH, git-lfs, docker.
# Leaves the staged source and binary in rebuild/work/<ref>/ (gitignored).
set -euo pipefail

ref=$1
tag=$2
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work="$here/work/$ref"

echo "== 1. Stage source of $ref ($(git -C "$repo" rev-parse --short "$ref")) in $work"
[ -e "$work" ] && { echo "$work exists; remove it first"; exit 1; }
mkdir -p "$work"
# git archive runs the LFS smudge filter, so the norm .mat files come out real.
git -C "$repo" archive "$ref" | tar -x -C "$work"
cd "$work"
for f in data/norm/*.mat; do
    head -c 100 "$f" | grep -q "git-lfs" && { echo "$f is an LFS pointer (run git lfs pull)"; exit 1; }
done

echo "== 2. Compile (about 1 minute)"
mkdir build
matlab -batch "mcc -m HarMNqEEG_main.m -o HarMNqEEG -d build -a harmnqeeg_fileio -a utility -a harmonize -a external -a derivatives_functions -a data/norm" > mcc.log 2>&1 \
    || { echo "mcc failed, see $work/mcc.log"; exit 1; }

echo "== 3. Build image $tag"
cp "$here/Dockerfile" "$here/HarMNqEEG.sh" build/
docker build -q -t "$tag" build

echo "== 4. Smoke test: runtime loads and rejects a bad path"
smoke=$(docker run --rm "$tag" HarMNqEEG.sh --raw_data_path /nonexistent 2>&1 || true)
if grep -q "is not a correct folder" <<< "$smoke"; then
    echo "OK: $tag built. Next: run the golden set (see rebuild/README.md)"
else
    echo "smoke test failed: runtime did not reach input validation"; echo "$smoke" | tail -5; exit 1
fi
