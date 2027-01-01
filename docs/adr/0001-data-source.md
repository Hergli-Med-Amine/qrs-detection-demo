# 1. Download from PhysioNet's AWS copy, with checksums

**Decision.** `data.py` downloads three files per record (`.hea`, `.dat`, `.atr`) from
`physionet-open.s3.amazonaws.com/mitdb/1.0.0`, and checks each one against PhysioNet's
`SHA256SUMS.txt`. `wfdb` reads the files.

**Why not `wfdb.dl_database`?** In wfdb 7.2.0 it contacts physionet.org before downloading and
needs the `physionet` package, which brings in `boto3`, `openpyxl` and others. Three plain HTTPS
downloads are easier to explain.

**Consequences.**
- The database version is fixed at 1.0.0, so results cannot change because the data changed.
- A file is written only after its checksum matches. To download again, delete `data/`.
