"""Acquire source archives locally, verify SHA-256 and parse monthly total returns."""
from pathlib import Path
import hashlib
import urllib.request
import zipfile
import csv
import re
import pandas as pd
import numpy as np

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/"
FILES = {
    "ftp_202412": {
        "6_Portfolios_2x3_CSV": "273199d12f4688643bd20d6884e14ac723cf206e4da6659d94ae27b9dc3f1689",
        "F-F_Research_Data_Factors_CSV": "fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2",
    },
    "ftp": {
        "6_Portfolios_2x3_CSV": "9b2df595953a45509158ce7f3d5efbf0a652024f55bf0c3e7e0974e24cf1d088",
        "F-F_Research_Data_Factors_CSV": "f1a8f8fbe751f733e5d4382744cbf0732160a288f10af8aba400867d8fa029ba",
    },
}
ASSETS = ["Small growth", "Small neutral", "Small value", "Large growth", "Large neutral", "Large value"]

def acquire(directory: Path, vintage: str, name: str, *, allow_changed_current=False):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{vintage}_{name}.zip"
    if not path.exists():
        with urllib.request.urlopen(f"{BASE}{vintage}/{name}.zip", timeout=60) as response:
            content = response.read()
        path.write_bytes(content)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != FILES[vintage][name] and not (vintage == "ftp" and allow_changed_current):
        raise ValueError(f"Archive hash mismatch: {path}; got {sha}. Do not silently accept revised data.")
    return path, sha

def parse_monthly(path, portfolio):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) != 1:
            raise ValueError("Expected exactly one member")
        lines = z.read(names[0]).decode("latin1").splitlines()
    if portfolio:
        start = next(i for i, line in enumerate(lines) if "Average Value Weighted Returns -- Monthly" in line)
        header = [x.strip() for x in next(csv.reader([lines[start+1]]))]
        if header[1:] != ["SMALL LoBM","ME1 BM2","SMALL HiBM","BIG LoBM","ME2 BM2","BIG HiBM"]:
            raise ValueError(f"Unexpected portfolio column order: {header}")
        cols = ASSETS
    else:
        start = next(i for i, line in enumerate(lines) if line.strip().startswith(",Mkt-RF")) - 1
        header = [x.strip() for x in next(csv.reader([lines[start+1]]))]
        if header[1:] != ["Mkt-RF","SMB","HML","RF"]:
            raise ValueError(f"Unexpected factor columns: {header}")
        cols = header[1:]
    values, dates = [], []
    for line in lines[start+2:]:
        row = next(csv.reader([line]))
        if not row or not re.fullmatch(r"\d{6}", row[0].strip()):
            break
        dates.append(pd.Period(row[0].strip(), freq="M"))
        v = np.array([float(x) for x in row[1:]])
        if len(v) != len(cols) or np.any(np.isin(v, [-99.99, -999])):
            raise ValueError(f"Invalid or missing return: {row}")
        values.append(v / 100)
    df = pd.DataFrame(values, index=pd.PeriodIndex(dates, freq="M"), columns=cols)
    if df.empty or not df.index.equals(pd.period_range(df.index[0], df.index[-1], freq="M")) or not np.isfinite(df).all().all():
        raise ValueError("Invalid monthly series")
    return df

def load(directory=Path("data"), vintage="ftp_202412", *, allow_changed_current=False):
    sources = [acquire(directory, vintage, k, allow_changed_current=allow_changed_current) for k in FILES[vintage]]
    p = parse_monthly(sources[0][0], True)
    f = parse_monthly(sources[1][0], False)
    if not p.index.equals(f.index):
        raise ValueError("Portfolio/market date mismatch")
    df = p.assign(Market=f["Mkt-RF"]+f["RF"], RF=f["RF"])
    if (df <= -1).any().any():
        raise ValueError("Invalid total return")
    return df, {path.name: sha for path, sha in sources}
