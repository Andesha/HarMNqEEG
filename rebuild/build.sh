#!/usr/bin/env bash
# Compile HarMNqEEG from a git ref and package it as a container image.
# Usage: rebuild/build.sh <git-ref> <image-tag>
#   rebuild/build.sh master harmnqeeg:1.0.1
# Needs: MATLAB R2021b + MATLAB Compiler on PATH, git-lfs, docker, python3.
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
declare -A norm_sizes=(
    [norm_log_gfavfa_bfvf_study.mat]=136146486
    [norm_riemlogm_gfavfa_bava_study.mat]=965370257
    [refM_riemlogm_global_1564.mat]=159557
)
for f in "${!norm_sizes[@]}"; do
    size=$(stat -c %s "data/norm/$f")
    [ "$size" = "${norm_sizes[$f]}" ] || { echo "data/norm/$f is $size bytes, expected ${norm_sizes[$f]} (run git lfs pull)"; exit 1; }
done

echo "== 2. Move FieldTrip MEX files into librarys_compilada_a_integrar/, as the 2022 build had them"
mkdir librarys_compilada_a_integrar
mv harmnqeeg_fileio/*.mex* librarys_compilada_a_integrar/
[ "$(ls librarys_compilada_a_integrar | wc -l)" = 58 ] || { echo "expected 58 MEX files"; exit 1; }

echo "== 3. Skip addpath(genpath(pwd)) when deployed"
# In a compiled app it can put the MCR cache's encrypted .m files on the path and break every call.
[ "$(grep -c '^addpath(genpath(pwd));$' HarMNqEEG_main.m)" = 1 ] || { echo "addpath line not found exactly once"; exit 1; }
sed -i 's/^addpath(genpath(pwd));$/if ~isdeployed, addpath(genpath(pwd)); end/' HarMNqEEG_main.m

echo "== 4. Compile (about 1 minute)"
mkdir build
matlab -batch "mcc -m HarMNqEEG_main.m -o HarMNqEEG -d build -a harmnqeeg_fileio/*.m -a utility -a harmonize -a external -a derivatives_functions -a data/norm -a librarys_compilada_a_integrar" > mcc.log 2>&1 \
    || { echo "mcc failed, see $work/mcc.log"; exit 1; }

echo "== 5. Check the packed files against the 2022 build"
python3 -I "$here/check_build.py" build

echo "== 6. Build image $tag"
cp "$here/Dockerfile" build/
printf '*\n!HarMNqEEG\n' > build/.dockerignore
docker build -q -t "$tag" build

echo "== 7. Smoke test: runtime loads and rejects a bad path"
smoke=$(docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -w /tmp "$tag" HarMNqEEG.sh --raw_data_path /nonexistent 2>&1 || true)
if grep -q "is not a correct folder" <<< "$smoke"; then
    echo "OK: $tag built. Next: verify with rebuild/golden (see rebuild/README.md)"
else
    echo "smoke test failed: runtime did not reach input validation"; exit 1
fi
