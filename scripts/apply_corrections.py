"""One-time tool (historical record): merge data/corrections_batch1.csv into data/annotation_sheet.csv (matched by id).
Makes a backup first. Only the rows listed in the corrections file are changed."""
import shutil, sys, pandas as pd
src, corr = "data/annotation_sheet.csv", sys.argv[1] if len(sys.argv) > 1 else "data/corrections_batch1.csv"
shutil.copy(src, src.replace(".csv", "_backup.csv"))
s = pd.read_csv(src).fillna(""); c = pd.read_csv(corr).fillna("")
s = s.set_index("id")
for _, r in c.iterrows():
    for col in ["JOB_TITLE", "COMPANY", "LOCATION", "keep", "notes"]:
        s.loc[r["id"], col] = r[col]
s.reset_index().to_csv(src, index=False, encoding="utf-8-sig")
print(f"Updated {len(c)} rows in {src} (backup saved).")