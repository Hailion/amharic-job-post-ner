"""
Single source of truth for post-collection privacy masking and the privacy audit.

Design rules
  * No function here ever prints or stores a matched phone number or name. Reports contain counts, post ids,
    digit 'shapes' (e.g. ddd ddd dddd) and file hashes only.
  * masking is idempotent: mask(mask(x)) == mask(x).
  * the audit compares a PRIVATE original (git-ignored, optional) with the PUBLIC release file, and ALWAYS fails if
    the public file still contains a match. Without the private original it runs in 'verify-release' mode.

CLI (run from the project root)
  python scripts/privacy_mask.py audit  --release data/jobs_raw_masked.csv [--baseline private/jobs_raw_original.csv]
  python scripts/privacy_mask.py mask   --baseline private/jobs_raw_original.csv --out data/jobs_raw_masked.csv
  python scripts/privacy_mask.py derived --text-source data/jobs_raw_masked.csv   # sanitise ner_bio / predictions / sheet
"""
import re, io, os, sys, json, hashlib, argparse
import pandas as pd


TOK = re.compile(
    r"<(?:PHONE|EMAIL|URL|HANDLE|PERSON)>|\w+|[^\w\s]",
    re.UNICODE
)            # same tokenizer as scripts/to_bio.py

# Ethiopian numbers: 0 + 2-digit area/operator code + 7 digits (or +251 / 251 + the same without the leading 0).
_SEP = r"(?:[\s-]?\d)"
PATTERNS = {
    "mobile":   (r"(?<!\d)(?:\+?251[\s-]?|0)[79]" + _SEP + r"{8}(?!\d)", "<PHONE>"),
    "landline": (r"(?<!\d)(?:\+?251[\s-]?|0)[1-5]\d" + _SEP + r"{7}(?!\d)", "<PHONE>"),   # 011 Addis, 022 Adama, 046 Hawassa, 058 Bahir Dar ...
    "email":    (r"\b[\w.+-]+@[\w-]+\.[\w.]+\b", "<EMAIL>"),
    "honorific_name": (r"(?:አቶ|ወ/ሮ|ወ/ሪት|ዶ/ር|\bMr\.?|\bMrs\.?|\bMs\.?)[ \t]+[\w\u1200-\u137F]{2,}(?:[ \t]+[\w\u1200-\u137F]{2,})?", "<PERSON>"),
}
ORDER = ["email", "landline", "mobile", "honorific_name"]
COMPILED = {k: (re.compile(p), r) for k, (p, r) in PATTERNS.items()}

def mask_text(t):
    for k in ORDER:
        rx, rep = COMPILED[k]; t = rx.sub(rep, t)
    return t

def shape(s):  # digits -> d, letters -> a: lets us inspect false positives without revealing a number
    return re.sub(r"\d", "d", re.sub(r"[^\W\d_]", "a", s))

def scan_series(texts, ids):
    """Content-free scan: {pattern: {'posts': n, 'ids': [...], 'regions': n, 'shapes': {shape: count}}}"""
    out = {}
    for k in ORDER:
        rx = COMPILED[k][0]; posts, regions, shapes = [], 0, {}
        for i, t in zip(ids, texts):
            ms = list(rx.finditer(t))
            if ms: posts.append(i); regions += len(ms)
            for m in ms: shapes[shape(m.group())] = shapes.get(shape(m.group()), 0) + 1
        out[k] = dict(posts=len(posts), ids=posts, regions=regions, shapes=shapes if k in ("landline", "mobile") else {})
    return out

def mask_tokens(text, tokens):
    """Token-count-preserving masking for derived files that store tokens: tokens inside a matched region become
    the placeholder token (one per original token), so token indices, gold tags and predictions stay aligned."""
    offs = [(m.group(), m.start(), m.end()) for m in TOK.finditer(text)]
    if [o[0] for o in offs] != list(tokens): return None          # cannot align: caller must handle
    new = list(tokens)
    for k in ORDER:
        rx, rep = COMPILED[k]
        for m in rx.finditer(text):
            for idx, (_, s, e) in enumerate(offs):
                if s < m.end() and e > m.start(): new[idx] = rep
    return new

def sha256(path): return hashlib.sha256(open(path, "rb").read()).hexdigest().upper()

def read_csv(path): return pd.read_csv(path, dtype=str, keep_default_na=False)

def audit(release, baseline=None, record_path=None):
    # baseline run -> the committed evidence record; verify-only run -> a separate file, so it never overwrites the evidence
    record_path = record_path or ("results/privacy_audit_record.json" if baseline else "results/privacy_verify_release.json")
    rel = read_csv(release)
    rec = dict(mode="verify-release" if baseline is None else "baseline-vs-release", release_file=os.path.basename(release),
               release_sha256=sha256(release), rows=len(rel), columns=rel.columns.tolist())
    res = scan_series(rel.text.tolist(), rel.id.tolist())
    rec["residual_in_release"] = {k: dict(posts=v["posts"], regions=v["regions"]) for k, v in res.items()}
    rec["placeholders_in_release"] = {p: int(rel.text.str.count(re.escape(p)).sum()) for p in ["<PHONE>", "<EMAIL>", "<URL>", "<HANDLE>", "<PERSON>"]}
    rec["idempotent"] = bool((rel.text.map(mask_text) == rel.text).all())
    if baseline is not None:
        base = read_csv(baseline)
        assert base.id.tolist() == rel.id.tolist(), "baseline and release differ in ids or order"
        for c in [c for c in base.columns if c != "text"]:
            assert (base[c] == rel[c]).all(), f"column {c} differs between baseline and release"
        bres = scan_series(base.text.tolist(), base.id.tolist())
        rec["baseline_file"] = os.path.basename(baseline); rec["baseline_sha256"] = sha256(baseline)
        rec["found_in_baseline"] = {k: dict(posts=v["posts"], ids=v["ids"], regions=v["regions"], shapes=v["shapes"]) for k, v in bres.items()}
        expected = base.text.map(mask_text)
        rec["release_equals_mask_of_baseline"] = bool((expected == rel.text).all())
        changed = base.index[base.text != rel.text].tolist()
        rec["changed_ids"] = [base.id[i] for i in changed]
        rec["unexpected_changes"] = [base.id[i] for i in changed if expected[i] != rel.text[i]]
    os.makedirs(os.path.dirname(record_path) or ".", exist_ok=True)
    json.dump(rec, open(record_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    leaks = sum(v["posts"] for v in res.values())
    assert leaks == 0, f"RELEASE FILE STILL CONTAINS MATCHES: { {k: v['posts'] for k, v in res.items() if v['posts']} }"
    if baseline is not None:
        assert rec["release_equals_mask_of_baseline"], "release is not the masked baseline (unexpected edits or stale file)"
    return rec

def mask_file(baseline, out):
    df = read_csv(baseline); df["text"] = df.text.map(mask_text)
    df.to_csv(out, index=False, encoding="utf-8-sig", lineterminator="\n")
    return sha256(out)

def sanitise_derived(text_source, ner_bio="data/ner_bio.jsonl", predictions="results/predictions.jsonl", sheet=None, outdir="sanitised"):
    """Re-create ner_bio.jsonl / predictions.jsonl (and the annotation sheet) with masked text, preserving token counts."""
    os.makedirs(outdir, exist_ok=True); report = {}
    rows = [json.loads(l) for l in open(ner_bio, encoding="utf-8")]; masked_tokens = {}; n = 0; unaligned = []
    for r in rows:
        nt = mask_tokens(r["text"], r["tokens"])
        if nt is None: unaligned.append(r["id"]); nt = r["tokens"]
        if nt != r["tokens"] or mask_text(r["text"]) != r["text"]:
            n += 1; masked_tokens[r["id"]] = nt; r["tokens"] = nt; r["text"] = mask_text(r["text"])
    with open(os.path.join(outdir, "ner_bio.jsonl"), "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    report["ner_bio_changed_posts"] = n; report["ner_bio_unaligned_posts"] = unaligned
    if predictions and os.path.exists(predictions):
        pn = 0
        with open(predictions, encoding="utf-8") as f, open(os.path.join(outdir, "predictions.jsonl"), "w", encoding="utf-8") as g:
            for l in f:
                r = json.loads(l)
                if r["id"] in masked_tokens and len(masked_tokens[r["id"]]) == len(r["tokens"]):
                    r["tokens"] = masked_tokens[r["id"]]; pn += 1
                g.write(json.dumps(r, ensure_ascii=False) + "\n")
        report["prediction_rows_changed"] = pn
    if sheet:
        df = pd.read_excel(sheet, dtype=str).fillna("") if sheet.endswith(".xlsx") else read_csv(sheet)
        before = int((df.text != df.text.map(mask_text)).sum()); df["text"] = df.text.map(mask_text)
        df.to_excel(os.path.join(outdir, "annotation_sheet.xlsx"), index=False); report["sheet_rows_changed"] = before
    return report

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit"); a.add_argument("--release", required=True); a.add_argument("--baseline")
    m = sub.add_parser("mask"); m.add_argument("--baseline", required=True); m.add_argument("--out", required=True)
    d = sub.add_parser("derived"); d.add_argument("--text-source", default=None); d.add_argument("--sheet", default=None)
    args = ap.parse_args()
    if args.cmd == "audit": print(json.dumps(audit(args.release, args.baseline), indent=2, ensure_ascii=False)[:2500])
    elif args.cmd == "mask": print("written; sha256 =", mask_file(args.baseline, args.out))
    else: print(sanitise_derived(args.text_source, sheet=args.sheet))
