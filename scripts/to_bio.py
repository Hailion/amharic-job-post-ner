"""
Convert the corrected annotation sheet into token-level BIO tags.
Policy: every exact mention of a corrected entity string in the post is tagged.

Run:  python scripts/to_bio.py
In :  data/annotation_sheet.csv  (after you corrected it)
Out:  data/ner_bio.jsonl  (id, channel, tokens, tags)  + prints a report
"""
import re, sys, os, json, pandas as pd
ENTS = ["JOB_TITLE", "COMPANY", "LOCATION"]

def has_ethiopic(s): return any("\u1200" <= ch <= "\u137F" for ch in s)

def load_sheet(path=None):
    """Read the annotation sheet from .xlsx or .csv, whatever encoding Excel used."""
    if path is None:
        path = "data/annotation_sheet.csv" if os.path.exists("data/annotation_sheet.csv") else "data/annotation_sheet.xlsx"
    if path.lower().endswith(".xlsx"):
        df = pd.read_excel(path, dtype=str)           # needs: pip install openpyxl
    else:
        df, last = None, None
        for enc in ("utf-8-sig", "utf-16", "cp1252"):
            try:
                df = pd.read_csv(path, dtype=str, encoding=enc, sep=None, engine="python"); break
            except Exception as e:
                last = e
        if df is None: raise SystemExit(f"Could not read {path}: {last}")
        if not df["text"].fillna("").map(has_ethiopic).any():
            raise SystemExit("The Amharic text in this CSV is damaged (no Ge'ez letters found). "
                             "Excel saved it in the wrong encoding. Re-save as 'CSV UTF-8 (Comma delimited)', "
                             "or save as .xlsx and pass that file: python scripts/to_bio.py data/annotation_sheet.xlsx")
    df = df.fillna("")
    df = df[df["text"].str.strip() != ""]             # drop empty rows
    df["keep"] = pd.to_numeric(df["keep"], errors="coerce").fillna(1).astype(int)
    return df

TOK = re.compile(r"\w+|[^\w\s]", re.UNICODE)

def tokenize(t): return [(m.group(), m.start(), m.end()) for m in TOK.finditer(t)]

def tag_row(text, spans):
    toks = tokenize(text); tags = ["O"] * len(toks); missing = []
    for ent, strings in spans:
        for s in strings:
            st = [x[0] for x in tokenize(s)]
            if not st: continue
            found = False
            for i in range(len(toks) - len(st) + 1):
                if [x[0] for x in toks[i:i+len(st)]] == st and all(t == "O" for t in tags[i:i+len(st)]):
                    tags[i] = f"B-{ent}"
                    for k in range(1, len(st)): tags[i+k] = f"I-{ent}"
                    found = True
            if not found: missing.append((ent, s))
    return [t[0] for t in toks], tags, missing

if __name__ == "__main__":
    df = load_sheet(sys.argv[1] if len(sys.argv) > 1 else None)
    df = df[df["keep"] == 1]
    out, miss_total, counts = [], 0, {e: 0 for e in ENTS}
    for _, r in df.iterrows():
        spans = [(e, [s.strip() for s in str(r[e]).split("|||") if s.strip()]) for e in ENTS]
        # longest strings first so a title is not swallowed by a shorter overlapping span
        spans = [(e, sorted(v, key=len, reverse=True)) for e, v in spans]
        toks, tags, missing = tag_row(r["text"], spans)
        for e in ENTS: counts[e] += sum(t == f"B-{e}" for t in tags)
        for e, s in missing:
            miss_total += 1; print(f"[id {r['id']}] {e} string not found in text: {s!r}")
        out.append(dict(id=int(r["id"]), channel=r["channel"], text=r["text"], tokens=toks, tags=tags))
    with open("data/ner_bio.jsonl", "w", encoding="utf-8") as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(f"\n{len(out)} posts | entity mentions: {counts} | strings not found: {miss_total}")