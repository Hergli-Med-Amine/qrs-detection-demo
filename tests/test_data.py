import hashlib
from pathlib import Path

import numpy as np
import pytest

from qrs import data


def test_keep_beats_removes_non_beat_symbols() -> None:
    # "+" rhythm change, "~" signal quality change, "|" artefact, "!" flutter wave
    samples = np.array([10, 20, 30, 40, 50, 60])
    symbols = ["+", "N", "~", "V", "|", "!"]

    beat_samples, beat_symbols = data.keep_beats(samples, symbols)

    assert beat_samples.tolist() == [20, 40]
    assert beat_symbols == ["N", "V"]


def test_keep_beats_accepts_empty_input() -> None:
    beat_samples, beat_symbols = data.keep_beats(np.array([], dtype=np.int64), [])

    assert beat_samples.tolist() == []
    assert beat_symbols == []


@pytest.mark.parametrize(
    ("lead_names", "expected"),
    [
        (["MLII", "V5"], 0),
        (["V5", "MLII"], 1),  # record 114
        (["V5", "V2"], 0),  # records 102 and 104: no MLII
    ],
)
def test_choose_lead(lead_names: list[str], expected: int) -> None:
    assert data.choose_lead(lead_names) == expected


def test_download_rejects_a_corrupted_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    good_checksum = hashlib.sha256(b"good").hexdigest()

    def fake_fetch(file_name: str) -> bytes:
        if file_name == "SHA256SUMS.txt":
            return f"{good_checksum} 100.hea\n".encode()
        return b"corrupted"

    monkeypatch.setattr(data, "fetch", fake_fetch)

    with pytest.raises(ValueError, match="checksum"):
        data.download_record("100", tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.integration
def test_record_100_annotations_sit_on_r_peaks() -> None:
    record = data.load_record("100")

    assert record.lead == "MLII"
    assert record.fs == 360
    assert len(record.signal) == 650_000
    assert len(record.beat_samples) == len(record.beat_symbols)

    # In record 100 the R-peak is the highest point around each beat.
    reach = round(0.1 * record.fs)
    offsets = []
    for sample in record.beat_samples:
        start = max(sample - reach, 0)
        highest = start + np.argmax(record.signal[start : sample + reach + 1])
        offsets.append(abs(highest - sample))
    close = np.array(offsets) <= round(0.02 * record.fs)
    assert close.mean() > 0.99
