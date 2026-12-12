# Data Cleaning Log

| # | Column | Issue | Action | Affected | Why |
|---|---|---|---|---|---|
| 1 | title | Leading/trailing or repeated internal spaces | strip() and collapse multiple spaces to one | 9 | Invisible spaces break grouping, filtering and lookups |
| 2 | cast | Leading/trailing or repeated internal spaces | strip() and collapse multiple spaces to one | 7 | Invisible spaces break grouping, filtering and lookups |
| 3 | date_added | Leading/trailing or repeated internal spaces | strip() and collapse multiple spaces to one | 88 | Invisible spaces break grouping, filtering and lookups |
| 4 | description | Leading/trailing or repeated internal spaces | strip() and collapse multiple spaces to one | 16 | Invisible spaces break grouping, filtering and lookups |
| 5 | rating, duration | Movie runtime (e.g. '74 min') stored in rating while duration was blank | Moved value into duration; rating set to missing | 3 | Verified by pattern '<n> min' in a rating field; rating is genuinely unknown for these titles |
| 6 | all columns | Exact duplicate rows checked | None found - nothing removed | 0 | Checked full-row duplicates |
| 7 | show_id | Duplicate primary keys checked | None found - nothing removed | 0 | show_id is a unique identifier |
| 8 | all columns except show_id | Case-insensitive duplicate check (same content, different show_id) | Removed 1 rows (kept first): ['s6530'] | 1 | Removed only when every other column is identical ignoring case |
| 9 | title | Titles that match ignoring case but differ in type, year, date_added, rating, cast or description (e.g. 'Death Note' TV Show vs Movie; 'Esperando la carroza' listed twice with different date_added/rating) | Reviewed and flagged; all kept (rows = titles involved) | 10 | Metadata differs, so they are not verified duplicates; deleting would risk losing valid data |
| 10 | rating | 'UR' (Unrated) and 'NR' (Not Rated) are the same category | Recoded UR -> NR | 3 | Both mean no official rating; merged to avoid split categories |
| 11 | rating | Blank rating | Filled with 'Unknown' | 7 | Rating cannot be inferred reliably; flagged instead of guessed |
| 12 | country | Stray leading/trailing/double commas (e.g. 'United States,') | Removed empty list items and normalised separator to ', ' | 7 | Prevents blank country values when splitting the list |
| 13 | country | Blank country | Filled with 'Unknown' | 831 | Cannot be inferred reliably |
| 14 | country | Reviewed all 122 distinct country names for misspellings | No misspellings found; historical names (Soviet Union, West Germany) kept as valid | 0 | Changes only made where verifiable |
| 15 | listed_in / type | Reviewed 42 distinct genres and 'type' values | Consistent - no changes needed | 0 | Verified by unique-value review |
| 16 | director | Blank director | Filled with 'Unknown' | 2634 | Names cannot be imputed; text label keeps the row and makes the gap filterable |
| 17 | cast | Blank cast | Filled with 'Unknown' | 825 | Names cannot be imputed; text label keeps the row and makes the gap filterable |
| 18 | date_added | Text such as 'September 25, 2021' (88 values had leading space) | Parsed to real date, stored as ISO YYYY-MM-DD | 8796 | Enables sorting and time analysis |
| 19 | date_added | Blank date_added | Left blank (not imputed) | 10 | An invented date would distort time-trend analysis |
| 20 | year_added, month_added | Needed for trend questions | Derived from date_added | 8796 | Original information preserved |
| 21 | date_added vs release_year | Added year earlier than release year | Flagged only - kept as-is | 14 | Plausible for titles added before release; not an error to correct |
| 22 | release_year | Verified integer type and range | Range 1925-2021, all integers | 0 | Validation only |
| 23 | duration | Text such as '90 min' / '2 Seasons' mixes number and unit | Split into numeric duration_value (integer) and duration_unit (min / seasons); original text kept | 8806 | Numeric column allows averages and comparisons |
