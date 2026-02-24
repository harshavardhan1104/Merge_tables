import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="CSV Missing Data Reconciler", layout="wide")

st.title("CSV Missing Data Reconciliation Tool")

# ---------------- Utility ----------------
def normalize_key(series):
    return series.astype(str).str.strip().str.lower()


# ---------------- File Upload ----------------
col1, col2 = st.columns(2)

with col1:
    file_a = st.file_uploader("Upload File A (Source of Truth)", type=["csv"])

with col2:
    file_b = st.file_uploader("Upload File B (Comparison File)", type=["csv"])

if not file_a or not file_b:
    st.info("Upload both files to continue")
    st.stop()

df_a = pd.read_csv(file_a)
df_b = pd.read_csv(file_b)

st.subheader("Preview Files")
st.write("File A Preview")
st.dataframe(df_a.head())

st.write("File B Preview")
st.dataframe(df_b.head())

# ---------------- Primary Key Selection ----------------
st.subheader("Select Primary Key")

common_cols = sorted(set(df_a.columns).intersection(df_b.columns))

if not common_cols:
    st.error("No common columns found between files")
    st.stop()

pk = st.selectbox("Primary Key Column", common_cols)

# ---------------- Column Mapping ----------------
st.subheader("Column Mapping")

st.write("Map columns from File B to File A (skip if same)")

mapping = {}

for col in df_a.columns:
    if col == pk:
        continue

    mapped_col = st.selectbox(
        f"File A column: `{col}`",
        options=["<skip>"] + list(df_b.columns),
        key=col
    )

    if mapped_col != "<skip>":
        mapping[mapped_col] = col

def apply_mapping(df, mapping):
    return df.rename(columns=mapping)

# ---------------- Reconciliation ----------------
st.subheader("Run Reconciliation")

if st.button("Find Missing Rows"):
    # Apply mapping
    df_b_mapped = apply_mapping(df_b, mapping)

    # Normalize PK
    df_a[pk] = normalize_key(df_a[pk])
    df_b_mapped[pk] = normalize_key(df_b_mapped[pk])

    # Build key set
    target_keys = set(df_b_mapped[pk])

    missing_df = df_a[~df_a[pk].isin(target_keys)]

    if missing_df.empty:
        st.success("No missing rows found")
        st.stop()

    st.success(f"Found {len(missing_df)} missing rows")

    # ---------------- Preview Output ----------------
    st.subheader("Missing Rows Preview")
    st.dataframe(missing_df.head(100))

    # ---------------- Download ----------------
    csv_buffer = BytesIO()
    missing_df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)

    st.download_button(
        label="Download Missing Rows CSV",
        data=csv_buffer,
        file_name="missing_rows.csv",
        mime="text/csv"
    )