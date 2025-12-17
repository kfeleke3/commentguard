from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

import pandas as pd
import requests


UCI_ZIP_URL = "https://archive.ics.uci.edu/static/public/380/youtube+spam+collection.zip"

FILES = [
    "Youtube01-Psy.csv",
    "Youtube02-KatyPerry.csv",
    "Youtube03-LMFAO.csv",
    "Youtube04-Eminem.csv",
    "Youtube05-Shakira.csv",
]


def download(url: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    out_path.write_bytes(r.content)


def extract(zip_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(out_dir)


def load_and_standardize(raw_dir: Path) -> pd.DataFrame:
    dfs = []
    for fname in FILES:
        fpath = raw_dir / fname
        df = pd.read_csv(fpath)

        # UCI files typically contain: COMMENT_ID, AUTHOR, DATE, CONTENT, CLASS (sometimes TAG)
        # Normalize column names to a stable schema.
        df.columns = [c.strip().lower() for c in df.columns]
        if "tag" in df.columns and "class" not in df.columns:
            df = df.rename(columns={"tag": "class"})

        required = {"comment_id", "author", "date", "content", "class"}
        missing = required - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns in {fname}: {missing}. Found: {df.columns.tolist()}")

        df["source_video"] = fname.replace(".csv", "")
        df["label"] = df["class"].astype(int)
        df = df.drop(columns=["class"])

        dfs.append(df)

    all_df = pd.concat(dfs, axis=0, ignore_index=True)
    return all_df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data", help="Base data directory")
    args = ap.parse_args()

    base = Path(args.data_dir)
    raw_dir = base / "raw" / "youtube_spam"
    processed_dir = base / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    zip_path = raw_dir / "youtube_spam_collection.zip"

    print(f"Downloading -> {zip_path}")
    download(UCI_ZIP_URL, zip_path)

    print(f"Extracting -> {raw_dir}")
    extract(zip_path, raw_dir)

    print("Loading + standardizing...")
    df = load_and_standardize(raw_dir)

    out_parquet = processed_dir / "youtube_spam.parquet"
    out_csv = processed_dir / "youtube_spam.csv"
    df.to_parquet(out_parquet, index=False)
    df.to_csv(out_csv, index=False)

    print("Done.")
    print(df.head())
    print("Rows:", len(df))
    print("Label counts:\n", df["label"].value_counts())


if __name__ == "__main__":
    main()