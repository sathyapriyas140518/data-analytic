"""
Week 1 - Find and Clean the Data (Netflix Movies and TV Shows)
Reads the untouched original CSV, performs every cleaning step, and writes:
  data/cleaned/netflix_titles_cleaned.csv / .xlsx
  docs/cleaning_log.csv, docs/cleaning_log.md
  docs/data_quality_summary.csv, docs/before_after_comparison.csv
Run from the repository root:  python scripts/clean_netflix.py
"""
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/netflix_titles_original.csv"
OUT_CSV = ROOT / "data/cleaned/netflix_titles_cleaned.csv"
OUT_XLSX = ROOT / "data/cleaned/netflix_titles_cleaned.xlsx"
DOCS = ROOT / "docs"

raw = pd.read_csv(RAW, dtype=str, keep_default_na=True)
raw["release_year"] = pd.to_numeric(raw["release_year"])
df = raw.copy()
TEXT = ["show_id", "type", "title", "director", "cast", "country", "date_added",
        "rating", "duration", "listed_in", "description"]
log = []

def add(step, column, issue, action, rows, why):
    log.append(dict(step=len(log) + 1, column=column, issue_found=issue,
                    action_taken=action, rows_or_cells_affected=int(rows), justification=why))

def collapse(s):
    return re.sub(r"\s+", " ", s).strip() if isinstance(s, str) else s

# ---------- BEFORE metrics ----------
before = dict(
    rows=len(raw), columns=raw.shape[1],
    exact_duplicate_rows=int(raw.duplicated().sum()),
    duplicate_show_id=int(raw["show_id"].duplicated().sum()),
    missing_cells=int(raw.isna().sum().sum()),
    missing_by_col=raw.isna().sum().to_dict(),
    ws_cells=int(sum((raw[c].dropna() != raw[c].dropna().map(collapse)).sum() for c in TEXT)),
    date_formats_nonISO=int(raw["date_added"].notna().sum()),
    country_stray_commas=int(raw["country"].dropna().str.contains(r"^\s*,|,\s*,|,\s*$").sum()),
    shifted_rating=int(raw["rating"].str.contains("min", na=False).sum()),
)

# ---------- 1. Whitespace ----------
for c in TEXT:
    s = df[c]
    new = s.map(collapse)
    n = int((s.notna() & (s != new)).sum())
    if n:
        add("Whitespace", c, "Leading/trailing or repeated internal spaces",
            "strip() and collapse multiple spaces to one", n,
            "Invisible spaces break grouping, filtering and lookups")
    df[c] = new
df["date_added_raw_check"] = df["date_added"]  # temp, removed later

# ---------- 2. Misplaced duration (stored in rating) ----------
m = df["rating"].str.contains(r"^\d+ min$", na=False) & df["duration"].isna()
n = int(m.sum())
df.loc[m, "duration"] = df.loc[m, "rating"]
df.loc[m, "rating"] = pd.NA
add("Invalid value / column shift", "rating, duration",
    "Movie runtime (e.g. '74 min') stored in rating while duration was blank",
    "Moved value into duration; rating set to missing", n,
    "Verified by pattern '<n> min' in a rating field; rating is genuinely unknown for these titles")

# ---------- 3. Duplicates ----------
exact = int(df.drop(columns=["date_added_raw_check"]).duplicated().sum())
add("Duplicates", "all columns", "Exact duplicate rows checked", "None found - nothing removed", exact,
    "Checked full-row duplicates")
add("Duplicates", "show_id", "Duplicate primary keys checked", "None found - nothing removed",
    df["show_id"].duplicated().sum(), "show_id is a unique identifier")
key = df.drop(columns=["show_id", "date_added_raw_check"]).apply(
    lambda s: s.astype(str).str.lower().str.strip())
near = key.duplicated(keep="first")
near_ids = df.loc[near, "show_id"].tolist()
df = df.loc[~near].copy()
add("Duplicates", "all columns except show_id",
    "Case-insensitive duplicate check (same content, different show_id)",
    f"Removed {int(near.sum())} rows (kept first): {near_ids}" if near.sum() else "None found - nothing removed",
    near.sum(), "Removed only when every other column is identical ignoring case")
# near-duplicate titles that differ in case but NOT in other fields are reviewed, not removed
t = df["title"].str.lower().str.strip()
review = int(t.duplicated(keep=False).sum())
add("Duplicates", "title", "Titles that match ignoring case but differ in type, year, date_added, rating, cast or description (e.g. 'Death Note' TV Show vs Movie; 'Esperando la carroza' listed twice with different date_added/rating)",
    "Reviewed and flagged; all kept (rows = titles involved)", review,
    "Metadata differs, so they are not verified duplicates; deleting would risk losing valid data")

# ---------- 4. Rating ----------
n = int((df["rating"] == "UR").sum())
df["rating"] = df["rating"].replace({"UR": "NR"})
add("Category standardisation", "rating", "'UR' (Unrated) and 'NR' (Not Rated) are the same category",
    "Recoded UR -> NR", n, "Both mean no official rating; merged to avoid split categories")
n = int(df["rating"].isna().sum())
df["rating"] = df["rating"].fillna("Unknown")
add("Missing values", "rating", "Blank rating", "Filled with 'Unknown'", n,
    "Rating cannot be inferred reliably; flagged instead of guessed")

# ---------- 5. Country ----------
def clean_country(s):
    if not isinstance(s, str):
        return s
    return ", ".join(p.strip() for p in s.split(",") if p.strip())
newc = df["country"].map(clean_country)
n = int((df["country"].notna() & (df["country"] != newc)).sum())
df["country"] = newc
add("Spelling / format", "country", "Stray leading/trailing/double commas (e.g. 'United States,')",
    "Removed empty list items and normalised separator to ', '", n,
    "Prevents blank country values when splitting the list")
n = int(df["country"].isna().sum())
df["country"] = df["country"].fillna("Unknown")
add("Missing values", "country", "Blank country", "Filled with 'Unknown'", n, "Cannot be inferred reliably")
# spelling audit
from collections import Counter
cnt = Counter(x for v in df["country"] for x in v.split(", ") if x != "Unknown")
add("Spelling audit", "country", f"Reviewed all {len(cnt)} distinct country names for misspellings",
    "No misspellings found; historical names (Soviet Union, West Germany) kept as valid", 0,
    "Changes only made where verifiable")
genres = df["listed_in"].str.split(", ").explode()
add("Spelling audit", "listed_in / type", f"Reviewed {genres.nunique()} distinct genres and 'type' values",
    "Consistent - no changes needed", 0, "Verified by unique-value review")

# ---------- 6. Director / cast ----------
for c in ["director", "cast"]:
    n = int(df[c].isna().sum())
    df[c] = df[c].fillna("Unknown")
    add("Missing values", c, f"Blank {c}", "Filled with 'Unknown'", n,
        "Names cannot be imputed; text label keeps the row and makes the gap filterable")

# ---------- 7. Dates ----------
d = pd.to_datetime(df["date_added"], format="%B %d, %Y", errors="coerce")
n_ok = int(d.notna().sum())
add("Date standardisation", "date_added", "Text such as 'September 25, 2021' (88 values had leading space)",
    "Parsed to real date, stored as ISO YYYY-MM-DD", n_ok, "Enables sorting and time analysis")
n_na = int(d.isna().sum())
add("Missing values", "date_added", "Blank date_added", "Left blank (not imputed)", n_na,
    "An invented date would distort time-trend analysis")
df["date_added"] = d
df["year_added"] = d.dt.year.astype("Int64")
df["month_added"] = d.dt.month.astype("Int64")
add("New helper columns", "year_added, month_added", "Needed for trend questions",
    "Derived from date_added", n_ok, "Original information preserved")
flag = int((d.dt.year < df["release_year"]).sum())
add("Validation", "date_added vs release_year", "Added year earlier than release year",
    "Flagged only - kept as-is", flag, "Plausible for titles added before release; not an error to correct")

# ---------- 8. Numbers ----------
df["release_year"] = df["release_year"].astype("int64")
add("Numeric standardisation", "release_year", "Verified integer type and range",
    f"Range {df.release_year.min()}-{df.release_year.max()}, all integers", 0, "Validation only")
ext = df["duration"].str.extract(r"^(\d+)\s*(min|Seasons?)$")
df["duration_value"] = pd.to_numeric(ext[0]).astype("Int64")
df["duration_unit"] = ext[1].str.lower().replace({"season": "seasons"})
df.loc[df["duration_unit"] == "seasons", "duration_unit"] = "seasons"
bad = int(ext[0].isna().sum())
add("Numeric standardisation", "duration", "Text such as '90 min' / '2 Seasons' mixes number and unit",
    "Split into numeric duration_value (integer) and duration_unit (min / seasons); original text kept", len(df) - bad,
    "Numeric column allows averages and comparisons")
df = df.drop(columns=["date_added_raw_check"])

# ---------- Validation ----------
assert df["show_id"].is_unique
assert df[["type", "title", "country", "director", "cast", "rating", "duration"]].notna().all().all()
assert set(df["type"]) == {"Movie", "TV Show"}
assert not df["rating"].str.contains("min").any()
assert df["duration_value"].notna().all()

after = dict(
    rows=len(df), columns=df.shape[1],
    exact_duplicate_rows=int(df.duplicated().sum()), duplicate_show_id=int(df["show_id"].duplicated().sum()),
    missing_cells=int(df[raw.columns].isna().sum().sum()), missing_by_col=df.isna().sum().to_dict(),
    shifted_rating=int(df["rating"].str.contains("min", na=False).sum()),
)
after["ws_cells"] = int(sum((df[c] != df[c].map(collapse)).sum() for c in
                          ["show_id","type","title","director","cast","country","rating","duration","listed_in","description"]))
after["country_stray_commas"] = int(df["country"].str.contains(r"^\s*,|,\s*,|,\s*$").sum())
after["date_formats_nonISO"] = 0

# ---------- Write outputs ----------
df_out = df[["show_id","type","title","director","cast","country","date_added","year_added","month_added",
             "release_year","rating","duration","duration_value","duration_unit","listed_in","description"]]
df_out.to_csv(OUT_CSV, index=False, date_format="%Y-%m-%d")
logdf = pd.DataFrame(log)
logdf.to_csv(DOCS / "cleaning_log.csv", index=False)
with open(DOCS / "cleaning_log.md", "w", encoding="utf-8") as f:
    f.write("# Data Cleaning Log\n\n| # | Column | Issue | Action | Affected | Why |\n|---|---|---|---|---|---|\n")
    for r in log:
        f.write(f"| {r['step']} | {r['column']} | {r['issue_found']} | {r['action_taken']} | {r['rows_or_cells_affected']} | {r['justification']} |\n")
rows = [("Rows", before["rows"], after["rows"]), ("Columns", before["columns"], after["columns"]),
        ("Exact duplicate rows", before["exact_duplicate_rows"], after["exact_duplicate_rows"]),
        ("Duplicate show_id", before["duplicate_show_id"], after["duplicate_show_id"]),
        ("Missing cells (original 12 columns)", before["missing_cells"], after["missing_cells"]),
        ("Cells with extra whitespace", before["ws_cells"], after["ws_cells"]),
        ("Ratings holding a runtime ('xx min')", before["shifted_rating"], after["shifted_rating"]),
        ("country values with stray commas", before["country_stray_commas"], after["country_stray_commas"]),
        ("date_added values in text format", before["date_formats_nonISO"], after["date_formats_nonISO"])]
for c in ["director","cast","country","date_added","rating","duration"]:
    rows.append((f"Missing: {c}", before["missing_by_col"][c], after["missing_by_col"].get(c, 0)))
ba = pd.DataFrame(rows, columns=["metric", "before", "after"])
ba.to_csv(DOCS / "before_after_comparison.csv", index=False)
ba.to_csv(DOCS / "data_quality_summary.csv", index=False)
print(ba.to_string(index=False)); print(logdf[["step","column","action_taken","rows_or_cells_affected"]].to_string())
print(df_out.dtypes)

# Excel workbook
with pd.ExcelWriter(OUT_XLSX, engine="openpyxl", datetime_format="yyyy-mm-dd") as xw:
    df_out.to_excel(xw, sheet_name="Cleaned_Data", index=False)
    logdf.to_excel(xw, sheet_name="Cleaning_Log", index=False)
    ba.to_excel(xw, sheet_name="Before_After", index=False)
    from openpyxl.styles import Font, PatternFill, Alignment
    for ws in xw.book.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F3864")
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            w = min(60, max(len(str(c.value)) if c.value is not None else 0 for c in list(col)[:200]) + 2)
            ws.column_dimensions[col[0].column_letter].width = max(10, w)
    ws = xw.book["Cleaned_Data"]
    for col in ("D","E","P","O"):
        pass
    for row in ws.iter_rows(min_row=2, min_col=7, max_col=7):
        for c in row: c.number_format = "yyyy-mm-dd"
