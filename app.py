"""
Offline demo. Run from the project folder:  python app.py
Needs: model_demo/ (saved by notebooks/04_demo.ipynb) and scripts/privacy_mask.py
"""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
import csv, html, re, sys
import numpy as np, torch, gradio as gr
from transformers import AutoTokenizer, AutoModelForTokenClassification

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import privacy_mask as pm

MODEL_DIR = os.path.join(ROOT, "model_demo")
if not os.path.exists(os.path.join(MODEL_DIR, "config.json")):
    raise SystemExit("model_demo/ not found. Download it from Google Drive into the project folder.")
ENTS = ["JOB_TITLE", "COMPANY", "LOCATION"]
LABELS = ["O"] + [f"{p}-{e}" for e in ENTS for p in ("B", "I")]
TOK = re.compile(r"\w+|[^\w\s]")
CHUNK = 80
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForTokenClassification.from_pretrained(MODEL_DIR).to(DEVICE).eval()

def anonymize(text):
    """Same masking as the released data: project module (e-mail, phone numbers, honorific names), then URLs and @handles."""
    text = pm.mask_text(text)
    text = re.sub(r"https?://\S+|t\.me/\S+|www\.\S+|bit\.ly/\S+", "<URL>", text, flags=re.I)
    return re.sub(r"@\w+", "<HANDLE>", text)

def predict_probs(chunks_words):
    """One forward pass. Returns (encoding, predicted label ids, their softmax probabilities), per sub-word position."""
    enc = tok(chunks_words, is_split_into_words=True, truncation=True, max_length=512, padding=True, return_tensors="pt")
    with torch.no_grad():
        logits = model(input_ids=enc["input_ids"].to(DEVICE), attention_mask=enc["attention_mask"].to(DEVICE)).logits
    conf, ids = torch.softmax(logits, -1).max(-1)
    return enc, ids.cpu().tolist(), conf.cpu().tolist()

def assemble(n_words, starts, word_ids_list, ids_list, conf_list):
    """Sub-word predictions -> one tag and one confidence per word (the first sub-word decides)."""
    tags, conf = ["O"] * n_words, [1.0] * n_words
    for start, wids, pids, cs in zip(starts, word_ids_list, ids_list, conf_list):
        prev = None
        for pos, w in enumerate(wids):
            if w is not None and w != prev: tags[start + w] = LABELS[pids[pos]]; conf[start + w] = cs[pos]
            prev = w
    prev, fixed = "O", []
    for t in tags:
        if t.startswith("I-") and (prev == "O" or prev[2:] != t[2:]): t = "B-" + t[2:]
        fixed.append(t); prev = t
    return fixed, conf

def tag_words(words):
    starts = list(range(0, len(words), CHUNK)); chunks = [words[s:s+CHUNK] for s in starts]
    enc, ids, cs = predict_probs(chunks)
    return assemble(len(words), starts, [enc.word_ids(i) for i in range(len(chunks))], ids, cs)

def tag_text(text, mask=True):
    if mask: text = anonymize(text)
    toks = [(m.group(), m.start(), m.end()) for m in TOK.finditer(text)]
    if not toks: return text, toks, [], []
    tags, conf = tag_words([t[0] for t in toks])
    return text, toks, tags, conf

def spans(tags):
    out, i = [], 0
    while i < len(tags):
        if tags[i].startswith("B-"):
            t, j = tags[i][2:], i
            while j + 1 < len(tags) and tags[j+1] == "I-" + t: j += 1
            out.append((t, i, j)); i = j + 1
        else: i += 1
    return out

COL = {"JOB_TITLE": "#ffe58f", "COMPANY": "#bae0ff", "LOCATION": "#b7eb8f"}

def entities(text, toks, tags, conf):
    return [dict(type=t, text=text[toks[i][1]:toks[j][2]], start=toks[i][1], end=toks[j][2],
                 conf=float(np.mean(conf[i:j+1]))) for t, i, j in spans(tags)]

def render(text, ents, thr, title=""):
    parts, pos = [], 0
    for e in sorted(ents, key=lambda e: e["start"]):
        parts.append(html.escape(text[pos:e["start"]]))
        body = html.escape(text[e["start"]:e["end"]])
        if e["conf"] >= thr:
            parts.append(f'<mark style="background:{COL[e["type"]]};padding:1px 3px;border-radius:3px;color:#000">{body}'
                         f'<sub style="font-size:70%"> {e["type"]} {e["conf"]:.2f}</sub></mark>')
        else:   # below the threshold: the model abstains, shown but not extracted
            parts.append(f'<span style="border-bottom:2px dashed #999;color:#555">{body}'
                         f'<sub style="font-size:70%"> unsure {e["conf"]:.2f}</sub></span>')
        pos = e["end"]
    parts.append(html.escape(text[pos:]))
    return (f'<div style="border:1px solid #ccc;padding:8px;margin:6px 0;border-radius:6px;color:inherit"><b>{html.escape(title)}</b><br>'
            + "".join(parts).replace("\n", "<br>") + "</div>")

def summary_table(ents, thr):
    rows = ""
    for t in ENTS:
        got = [e for e in ents if e["type"] == t and e["conf"] >= thr]
        seen = {}
        for e in got: seen.setdefault(e["text"], []).append(e["conf"])
        cell = "; ".join(f'<b>{html.escape(k)}</b> ({np.mean(v):.2f})' for k, v in seen.items()) or "<i>nothing found</i>"
        rows += f'<tr><td style="padding:2px 10px"><mark style="background:{COL[t]};color:#000">{t}</mark></td><td style="padding:2px 10px">{cell}</td></tr>'
    unsure = [e for e in ents if e["conf"] < thr]
    note = f'<div style="margin-top:4px;color:#888">{len(unsure)} span(s) below the {thr:.2f} confidence threshold were left out.</div>' if unsure else ""
    return f'<table>{rows}</table>{note}'

# ---- audit flags: simple patterns from notebook 03, NOT the model ----
def gender_req(t):
    m = re.search(r"[ጾፆ]ታ\s*[:፡\-]*\s*([^\n]{0,18})", t)
    if not m: return "unspecified"
    v = m.group(1)
    male = "ወንድ" in v or bool(re.search(r"(^|[/\s])ወ($|[/\s])", v))
    fem = "ሴት" in v or bool(re.search(r"(^|[/\s])ሴ($|[/\s])", v))
    return "both / open" if male and fem else "male only" if male else "female only" if fem else "unspecified"

def age_req(t):
    m = re.search(r"(?:ዕድሜ|እድሜ)[^\d\n]{0,14}(\d{2})\s*(?:[-–_]|እስከ|ከ)?\s*(\d{2})", t)
    return bool(m) and 15 <= int(m.group(1)) < int(m.group(2)) <= 70

def flags_html(text):
    g, a = gender_req(text), age_req(text)
    items = []
    if g in ("female only", "male only"): items.append(f"gender requirement: <b>{g}</b>")
    if a: items.append("age limit stated")
    if not items: return ""
    return ('<div style="border-left:4px solid #d9534f;padding:4px 8px;margin:6px 0;color:inherit">'
            '<b>Audit flag:</b> ' + "; ".join(items) + '. Ads with such requirements should be reviewed by a person before use '
            '(pattern check from the ethical audit, not a model output).</div>')
SAMPLES = {
    "Structured ad (invented)":
"""የስራው መጠሪያ: Accountant

የስራው አይነት: በተመደቡበት የሚሰራ - ቋሚ

የስራው ቦታ: አዲስ አበባ, ኢትዮጲያ

የአመልካቾች ጾታ: ሴት

ደሞዝ/ክፍያ: 15,000 ብር ወርሃዊ

የማመልከቻ ማብቂያ ቀን: January 10th, 2027

የስራው ዝርዝር:
Example Trading PLC is seeking an experienced accountant to manage daily bookkeeping and monthly reports.
Call 0911 000 000 or write to hr@example.test""",
    "Free-text job list (invented)":
"""📢 የቅጥር ማስታወቂያ

ናሙና ንግድ ድርጅት በሚከተሉት ክፍት የሥራ መደቦች ሠራተኞችን መቅጠር ይፈልጋል።

ክፍት የሥራ መደቦች
1. ሂሳብ ሹም
2. ሽያጭ ሰራተኛ
3. ሹፌር

📍 የሥራ ቦታ፡ ሀዋሳ
እድሜ 20-35
ለበለጠ መረጃ @sample_hr""",
}

NAMES = {"JOB_TITLE": "💼 Job title", "COMPANY": "🏢 Company", "LOCATION": "📍 Location"}
BOX = "border:1px solid #8884;border-radius:12px;padding:12px 16px;"

def cards(ents, thr):
    out = ""
    for t in ENTS:
        best = {}
        for e in ents:
            if e["type"] == t and e["conf"] >= thr: best[e["text"]] = max(e["conf"], best.get(e["text"], 0))
        rows = "".join(f'<div style="margin-top:8px"><b>{html.escape(k)}</b><div style="background:#8883;border-radius:4px;height:6px">'
                       f'<div style="width:{v*100:.0f}%;height:6px;border-radius:4px;background:{COL[t]}"></div></div>'
                       f'<small>{v:.0%} model score</small></div>' for k, v in best.items()) or "<p><i>Nothing found</i></p>"
        out += f'<div style="{BOX}flex:1;min-width:200px;border-top:5px solid {COL[t]}"><div>{NAMES[t]}</div>{rows}</div>'
    low = sum(e["conf"] < thr for e in ents)
    note = f"<p>{low} uncertain span(s) left out. Lower the slider to include them.</p>" if low else ""
    return f'<div style="display:flex;gap:12px;flex-wrap:wrap">{out}</div>{note}'


def found(ents, t, thr):
    return "; ".join(dict.fromkeys(e["text"] for e in ents if e["type"] == t and e["conf"] >= thr))

def extract(text, thr):
    if not (text or "").strip():
        return "<p>Enter a job post first.</p>", "", "", "", "", "", ""
    clean, toks, tags, conf = tag_text(text)
    ents = entities(clean, toks, tags, conf)
    return (cards(ents, thr), render(clean, ents, thr, "Where each item was found"), flags_html(text),
            *[found(ents, t, thr) for t in ENTS], "")

def build_and_extract(title, company, city, gender, details, thr):
    lines = [f"የስራው መጠሪያ: {title}", f"የስራው ቦታ: {city}"]
    if gender != "Not stated":
        lines.append("የአመልካቾች ጾታ: " + {"Female": "ሴት", "Male": "ወንድ"}[gender])
    lines += ["የስራው ዝርዝር:", f"{company} {details}".strip()]
    post = "\n\n".join(lines)
    return (post, *extract(post, thr))

def save(title, company, location):
    path = os.path.join(ROOT, "private", "demo_reviews.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new: w.writerow(["job_title", "company", "location"])
        w.writerow([pm.mask_text(v) for v in (title, company, location)])
    return "Saved to private/demo_reviews.csv"

theme = gr.themes.Soft(font=["system-ui", "sans-serif"], font_mono=["monospace"])
with gr.Blocks(title="Amharic Job Post Extractor") as app:
    gr.Markdown("# 🔎 Amharic Job Post Extractor\nEnter a post, extract, then **check and correct** the form.")
    with gr.Row():
        with gr.Column(scale=2):
            with gr.Tab("Paste a post"):
                pick = gr.Dropdown(list(SAMPLES), value=list(SAMPLES)[0], label="Example posts")
                box = gr.Textbox(SAMPLES[list(SAMPLES)[0]], lines=14, label="Job post")
                go = gr.Button("Extract", variant="primary")
            with gr.Tab("Fill in a form"):
                f_title = gr.Textbox(label="Job title", placeholder="Accountant")
                f_company = gr.Textbox(label="Company", placeholder="Example Trading PLC")
                f_city = gr.Textbox(label="City", placeholder="አዲስ አበባ")
                f_gender = gr.Radio(["Not stated", "Female", "Male"], value="Not stated", label="Gender requirement")
                f_details = gr.Textbox(label="Description (follows the company name)", value="is looking for applicants.")
                made = gr.Button("Build post and extract", variant="primary")
            thr = gr.Slider(0, 0.95, value=0.5, step=0.05, label="Hide results scored below")
        with gr.Column(scale=3):
            res = gr.HTML("<p>Results appear here.</p>")
            flags = gr.HTML()
            with gr.Group():
                o_title = gr.Textbox(label="💼 Job title (editable)")
                o_company = gr.Textbox(label="🏢 Company (editable)")
                o_location = gr.Textbox(label="📍 Location (editable)")
            keep = gr.Button("Confirm and save")
            status = gr.Markdown()
            marked = gr.HTML()
    outs = [res, marked, flags, o_title, o_company, o_location, status]
    pick.change(lambda k: SAMPLES[k], pick, box)
    go.click(extract, [box, thr], outs)
    made.click(build_and_extract, [f_title, f_company, f_city, f_gender, f_details, thr], [box] + outs)
    keep.click(save, [o_title, o_company, o_location], status)

app.launch(server_name="127.0.0.1", inbrowser=True, theme=theme)
