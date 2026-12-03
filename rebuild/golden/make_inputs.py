"""Build HarMNqEEG golden-set inputs from Face13 raw BioSemi BDF.

Usage: uv run make_inputs.py /path/to/Face13 [inputs_dir]

For each subject, takes run F_1, average-references all 128 channels,
high-passes at 0.5 Hz, resamples to 200 Hz, keeps the 19 BioSemi electrodes
nearest the 10-20 sites (renamed to the tool's T3/T4/T5/T6 convention), and
cuts the first N_EPOCHS 2.56 s epochs. Writes the same data two ways:

  mat/P01.mat                     self-contained struct, the tool's .mat path
  bids/sub-P01/eeg/*.edf + metadata.tsv   FieldTrip fileio path via BIDS

Metadata is a fixed placeholder: the golden set tests reproducibility, not
clinical validity.
"""

import sys
from pathlib import Path

import mne
import numpy as np
from edfio import Edf, EdfSignal
from scipy.io import savemat

# 10-20 name (tool convention) -> nearest BioSemi 128 electrode, by angle on
# the unit sphere between MNE's biosemi128 and standard_1020 montages (max 9.6 deg).
CHANNELS = {
    "Fp1": "C29", "Fp2": "C16", "F3": "D4", "F4": "C4", "C3": "D19",
    "C4": "B22", "P3": "A18", "P4": "B4", "O1": "A16", "O2": "A29",
    "F7": "D7", "F8": "C7", "T3": "D24", "T4": "B14", "T5": "A10",
    "T6": "B7", "Fz": "C21", "Cz": "A1", "Pz": "A19",
}  # fmt: skip
SCALP = [f"{bank}{i}" for bank in "ABCD" for i in range(1, 33)]
SUBJECTS = [f"P{i:02d}" for i in range(1, 11)]
SFREQ = 200.0
EPOCH_LEN = 512  # 2.56 s at 200 Hz, the tool's default
N_EPOCHS = 60
META = {
    "reference": "Average",
    "age": 21.5,
    "sex": "U",
    "country": "Canada",
    "eeg_device": "BioSemi",
}


def load_epochs(bdf: Path) -> np.ndarray:
    """Return a (19, EPOCH_LEN, N_EPOCHS) array in microvolts."""
    raw = mne.io.read_raw_bdf(bdf, preload=True, verbose="error")
    # Explicit 128 scalp channels: some runs also carry GSR/Temp channels that MNE types as EEG.
    raw.pick(SCALP).set_eeg_reference("average", verbose="error")
    raw.filter(l_freq=0.5, h_freq=None, verbose="error")
    raw.resample(SFREQ, verbose="error")
    data = raw.get_data(picks=list(CHANNELS.values())) * 1e6
    n = EPOCH_LEN * N_EPOCHS
    if data.shape[1] < n:
        raise ValueError(f"{bdf.name}: only {data.shape[1]} samples, need {n}")
    return data[:, :n].reshape(len(CHANNELS), N_EPOCHS, EPOCH_LEN).transpose(0, 2, 1)


def write_mat(path: Path, code: str, epochs: np.ndarray) -> None:
    savemat(
        path,
        {
            "data": epochs,
            "sampling_freq": SFREQ,
            "cnames": np.array(list(CHANNELS), dtype=object).reshape(-1, 1),
            "data_code": code,
            **META,
        },
    )


def write_edf(path: Path, epochs: np.ndarray) -> None:
    # One EDF data record per epoch: the tool computes epoch size as Fs * record duration.
    cont = epochs.transpose(0, 2, 1).reshape(len(CHANNELS), -1)
    signals = [
        EdfSignal(x, sampling_frequency=SFREQ, label=name, physical_dimension="uV")
        for name, x in zip(CHANNELS, cont)
    ]
    Edf(signals, data_record_duration=EPOCH_LEN / SFREQ).write(path)


def main(face13: Path, out: Path) -> None:
    (out / "mat").mkdir(parents=True, exist_ok=True)
    rows = ["data_code\treference\tage\tsex\tcountry\teeg_device"]
    for sub in SUBJECTS:
        epochs = load_epochs(face13 / "sourcedata" / f"IC_trn_{sub}_F_1.bdf")
        write_mat(out / "mat" / f"{sub}.mat", sub, epochs)
        eeg_dir = out / "bids" / f"sub-{sub}" / "eeg"
        eeg_dir.mkdir(parents=True, exist_ok=True)
        write_edf(eeg_dir / f"sub-{sub}_task-face_eeg.edf", epochs)
        # Comma decimal: the 1.0.0 reader parses age as text, see HarMNqEEG_read_subjects_metadata.m
        age = str(META["age"]).replace(".", ",")
        rows.append(
            f"sub-{sub}\t{META['reference']}\t{age}\t{META['sex']}\t{META['country']}\t{META['eeg_device']}"
        )
        print(sub, epochs.shape)
    (out / "metadata.tsv").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else "inputs"))
