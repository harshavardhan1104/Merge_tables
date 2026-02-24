import pandas as pd
import os

CHUNKSIZE = 200_000

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def normalize_key(series):
    """
    Normalize primary key values for safe comparison
    """
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
    )


def get_user_column_mapping(cols_a, cols_b):
    print("\nColumns in File A:", cols_a)
    print("Columns in File B:", cols_b)
    print("\nMap columns: FileA_col=FileB_col, type 'done' to finish")

    mapping = {}
    while True:
        x = input("Mapping: ").strip()
        if x.lower() == "done":
            break
        if "=" not in x:
            print("Invalid format")
            continue
        a, b = map(str.strip, x.split("="))
        if a not in cols_a or b not in cols_b:
            print("Invalid column names")
            continue
        mapping[a] = b
    return mapping


def apply_mapping(df, mapping):
    reverse = {v: k for k, v in mapping.items()}
    return df.rename(columns=reverse)


def detect_primary_key(csv_path, sample_size=50_000):
    df = pd.read_csv(csv_path, nrows=sample_size)
    for col in df.columns:
        if df[col].is_unique and df[col].notna().all():
            return col
    raise ValueError("No reliable primary key found")


def extract_missing_rows(source_csv, target_csv):
    cols_a = list(pd.read_csv(source_csv, nrows=0).columns)
    cols_b = list(pd.read_csv(target_csv, nrows=0).columns)

    mapping = get_user_column_mapping(cols_a, cols_b)

    pk = detect_primary_key(source_csv)
    print(f"\n[INFO] Primary key: {pk}")

    # -------- ask user for output file name --------
    out_name = input("\nEnter output file name (without .csv): ").strip()
    if not out_name:
        raise ValueError("Output file name cannot be empty")

    if not out_name.lower().endswith(".csv"):
        out_name += ".csv"

    output_csv = os.path.join(OUTPUT_DIR, out_name)

    # -------- load target keys (normalized) --------
    target_keys = set()
    for chunk in pd.read_csv(target_csv, chunksize=CHUNKSIZE):
        chunk = apply_mapping(chunk, mapping)
        chunk[pk] = normalize_key(chunk[pk])
        target_keys.update(chunk[pk])

    first_write = True
    missing_found = False

    # -------- compare source --------
    for chunk in pd.read_csv(source_csv, chunksize=CHUNKSIZE):
        chunk = apply_mapping(chunk, mapping)
        chunk[pk] = normalize_key(chunk[pk])

        missing = chunk[~chunk[pk].isin(target_keys)]

        if not missing.empty:
            missing_found = True
            missing.to_csv(
                output_csv,
                mode="w" if first_write else "a",
                index=False,
                header=first_write
            )
            first_write = False

    if missing_found:
        print(f"\n[DONE] Missing rows written to:\n{output_csv}")
    else:
        print("\n[DONE] No missing rows found. No file created.")

def main():
    extract_missing_rows("smart_Anamoly_det2.csv", "smart_Anamoly_det.csv")


if __name__ == "__main__":
    main()