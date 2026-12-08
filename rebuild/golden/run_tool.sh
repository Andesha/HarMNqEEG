#!/usr/bin/env bash
# Run a HarMNqEEG image over the golden inputs, both input paths.
# Usage: ./run_tool.sh <image> <output_dir>
#   ./run_tool.sh harmnqeeg:1.1.0 expected
set -euo pipefail

image=$1
out=$(realpath -m "$2")
inputs=$(realpath "$(dirname "$0")/inputs")
flags=(--log --riemlogm --batch_correction DEDAAS-NewYork_1970s --FFT_coefs --Mean_Age_Cross)

run() {  # <name> <extra HarMNqEEG.sh args...>
    local name=$1; shift
    mkdir -p "$out/$name"
    # -w /out: images built before the addpath fix in HarMNqEEG_main.m (1.0.0 and the
    # 2022-based 1.1.0 builds) break when started from / with the runtime cache there.
    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -w /out \
        -v "$inputs:/data:ro" -v "$out/$name:/out" "$image" \
        HarMNqEEG.sh --generate_cross_spectra "$@" "${flags[@]}" --outputFolder_path /out \
        > "$out/$name.stdout" 2>&1
}

run mat --raw_data_path /data/mat
run bids --raw_data_path /data/bids --subjects_metadata /data/metadata.tsv
echo "done: $out"
