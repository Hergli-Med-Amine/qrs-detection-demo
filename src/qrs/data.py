"""Download MIT-BIH records, pick the ECG lead and keep only the beat annotations."""

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import wfdb
from numpy.typing import NDArray

# PhysioNet's own public copy of the database on AWS, pinned to version 1.0.0.
BASE_URL = "https://physionet-open.s3.amazonaws.com/mitdb/1.0.0"

DATA_DIR = Path("data")

# The 48 records, from https://physionet.org/files/mitdb/1.0.0/RECORDS
# fmt: off
RECORD_NAMES = [
    "100", "101", "102", "103", "104", "105", "106", "107", "108", "109", "111", "112",
    "113", "114", "115", "116", "117", "118", "119", "121", "122", "123", "124", "200",
    "201", "202", "203", "205", "207", "208", "209", "210", "212", "213", "214", "215",
    "217", "219", "220", "221", "222", "223", "228", "230", "231", "232", "233", "234",
]
# fmt: on

# Records with paced beats, from "Selection criteria" in the MIT-BIH directory,
# https://physionet.org/files/mitdb/1.0.0/mitdbdir/intro.htm
PACED_RECORDS = frozenset({"102", "104", "107", "217"})

PREFERRED_LEAD = "MLII"

# Symbols that mark a beat. Meanings: MIT-BIH directory, "Symbols used in plots",
# https://physionet.org/files/mitdb/1.0.0/mitdbdir/intro.htm#symbols
# Beat or not: the isqrs table in WFDB's ecgmap.h, minus "!" (ventricular flutter wave),
# https://github.com/bemoody/wfdb/blob/master/lib/ecgmap.h
# Why "!" is dropped: docs/adr/0003-beat-annotations.md
BEAT_SYMBOLS = frozenset(
    {
        "N",  # normal beat
        "L",  # left bundle branch block beat
        "R",  # right bundle branch block beat
        "B",  # bundle branch block beat (unspecified)
        "A",  # atrial premature beat
        "a",  # aberrated atrial premature beat
        "J",  # nodal (junctional) premature beat
        "S",  # supraventricular premature or ectopic beat
        "V",  # premature ventricular contraction
        "r",  # R-on-T premature ventricular contraction
        "F",  # fusion of ventricular and normal beat
        "e",  # atrial escape beat
        "j",  # nodal (junctional) escape beat
        "n",  # supraventricular escape beat
        "E",  # ventricular escape beat
        "/",  # paced beat
        "f",  # fusion of paced and normal beat
        "Q",  # unclassifiable beat
        "?",  # beat not classified during learning
    }
)


@dataclass(frozen=True)
class Record:
    """One lead of one recording, with its reference beats."""

    name: str
    lead: str
    fs: int  # sampling rate in Hz
    signal: NDArray[np.float64]  # in mV
    beat_samples: NDArray[np.int64]  # sample index of each reference beat
    beat_symbols: list[str]  # annotation symbol of each reference beat


def fetch(file_name: str) -> bytes:
    """Return the content of one database file from PhysioNet."""
    with urllib.request.urlopen(f"{BASE_URL}/{file_name}", timeout=60) as response:
        content: bytes = response.read()
    return content


def parse_checksums(text: str) -> dict[str, str]:
    """Turn the lines "<sha256> <file name>" into {file name: sha256}."""
    checksums = {}
    for line in text.splitlines():
        sha256, file_name = line.split()
        checksums[file_name] = sha256
    return checksums


def download_record(name: str, data_dir: Path = DATA_DIR) -> None:
    """Download the header, signal and annotation files of a record, if not already there."""
    paths = [data_dir / f"{name}.{extension}" for extension in ("hea", "dat", "atr")]
    missing = [path for path in paths if not path.exists()]
    if not missing:
        return

    data_dir.mkdir(parents=True, exist_ok=True)
    checksums = parse_checksums(fetch("SHA256SUMS.txt").decode())
    for path in missing:
        content = fetch(path.name)
        # Checked before writing, so a file in data/ is always a complete one.
        if hashlib.sha256(content).hexdigest() != checksums[path.name]:
            raise ValueError(f"{path.name}: download does not match PhysioNet's checksum")
        path.write_bytes(content)


def choose_lead(lead_names: list[str]) -> int:
    """Return the index of MLII, or 0 (the first channel) when the record has no MLII."""
    # Records 102 and 104 have only V5 and V2. See docs/adr/0002-lead-selection.md.
    if PREFERRED_LEAD in lead_names:
        return lead_names.index(PREFERRED_LEAD)
    return 0


def keep_beats(
    samples: NDArray[np.int64], symbols: list[str]
) -> tuple[NDArray[np.int64], list[str]]:
    """Drop every annotation that does not mark a beat (rhythm, noise, ...)."""
    is_beat = np.array([symbol in BEAT_SYMBOLS for symbol in symbols], dtype=bool)
    return samples[is_beat], [symbol for symbol in symbols if symbol in BEAT_SYMBOLS]


def load_record(name: str, data_dir: Path = DATA_DIR) -> Record:
    """Load a record, downloading it first if needed."""
    download_record(name, data_dir)
    path = str(data_dir / name)
    recording = wfdb.read_record(path, layout="uniform")
    annotation = wfdb.read_annotations(path, annotator="atr")

    lead_names = [signal.name for signal in recording.metadata.signals]
    lead_index = choose_lead(lead_names)
    beat_samples, beat_symbols = keep_beats(
        np.asarray(annotation.sample, dtype=np.int64), annotation.symbol
    )
    return Record(
        name=name,
        lead=lead_names[lead_index],
        fs=int(recording.metadata.fs),
        signal=recording.signals.values[:, lead_index],
        beat_samples=beat_samples,
        beat_symbols=beat_symbols,
    )
