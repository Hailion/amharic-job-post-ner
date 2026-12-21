# Amharic Job-Post NER

Named entity recognition for **code-mixed Amharic job posts** from public Telegram channels.
Entities: `JOB_TITLE`, `COMPANY`, `LOCATION`.

Compares **rule-based**, **CRF** and **AfroXLMR** (`Davlan/afro-xlmr-base`) taggers, evaluated in-distribution
and **across channels**, with an ethical audit (bias, privacy, script gap) and proposed mitigations.

> Course: **ArIn7017** · Assignment 2 (Practical NLP System Project, Project 3) · Student: **[NAME, ID]** · Instructor: **DrGirma Neshir**
> Repository: **https://github.com/Hailion/amharic-job-post-ner**

## Data Source

**Type: self-collected** (highest credit category), annotated by the author.

| Item | Details |
|---|---|
| Method | Telegram API via Telethon (`scripts/collect_jobs.py`), **public channels only** |
| Channels | `afriworkamharic`, `sera7`, `hahujobs`, `Ethiojob1Vacancy` |
| Collection date | **[from data/provenance.json → collected_on]** |
| Post date range | **[from data/provenance.json → post_date_range]**. Note: `afriworkamharic` covers only 5-20 Dec 2026 (the script stops at 1,000 posts per channel). |
| Collected | 1,091 unique posts after de-duplication (`data/jobs_raw_anonymized.csv`) |
| Annotated | 600 posts sampled for annotation (all non-template posts + a random sample of `afriworkamharic`), seed 42 |
| Final labeled set | 557 posts (`data/ner_bio.jsonl`): 917 `JOB_TITLE`, 438 `COMPANY`, 537 `LOCATION` mentions |
| Excluded | `Ethiojob1Vacancy` (not job ads: scam warnings, promotions, exam results) and 35 sampled posts marked `keep = 0` (promotions, scholarships, greetings, fragments). Reasons are in the `notes` column. |

Labeled posts per channel: `afriworkamharic` 486, `hahujobs` 45, `sera7` 26.

**Consent / permission.** Only publicly readable channel content was collected through the official API, with no private
chats or login-gated groups. No consent was requested from channel owners or from the people named in posts. This is a
limitation, see the ethical audit. Nothing about message authors is stored (no user IDs, usernames or profile data).

**Anonymization at collection time.** Phone numbers, e-mail addresses, URLs and @handles are replaced by
`<PHONE>`, `<EMAIL>`, `<URL>`, `<HANDLE>`. **Names of private individuals are not masked** and may remain in post text.

**Use and license.** The posts belong to their original publishers. The dataset is shared **for academic evaluation only**,
not for redistribution or commercial use. Owners who want a post removed can open an issue: **haileamlakgashaw@gmail.com**.
The code is released under the MIT license **[confirm with your instructor]**.

### Annotation process
- Guidelines: `data/annotation_guidelines.md` (includes the consistency rules decided during annotation).
- Template posts (`afriworkamharic`, `hahujobs`) were **pre-filled by rules** (`scripts/pretag.py`) and corrected by hand.
  The annotator changed ~9% of the title and ~2% of the company pre-tags on `afriworkamharic`
  **[update these figures from your final sheet]**.
- A batch of 61 free-text posts was **drafted with LLM assistance** and verified against the post text
  (`scripts/build_corrections.py`, `data/corrections_batch1.csv`). Every label string is checked to appear verbatim in its post.
- Final labels: `data/annotation_sheet.xlsx` → converted to token-level BIO tags by `scripts/to_bio.py`.
- **Inter-annotator agreement:** **[TODO: a second annotator labels 60 random posts; report agreement here]**

**Known data limitations.** The data is code-mixed: ~93% of company and ~72% of job-title spans are in Latin script,
while ~91% of locations are in Amharic script. One channel (`afriworkamharic`) dominates and posts follow a template,
and the 26 `sera7` posts are too few for stable per-channel scores.

## Evaluation design
- **Split A (random):** 70/15/15, stratified by channel.
- **Split B (cross-channel):** train on `afriworkamharic`, test on `hahujobs` + `sera7`.
- Metric: entity-level micro precision/recall/F1 (`seqeval`, strict IOB2), reported overall and per entity type,
  per channel and per script (Latin vs. Amharic).
- Caveat: the rule baseline uses the same rule family as the pre-annotation, so it is advantaged on posts where the
  pre-tags were accepted unchanged.

## Results

**[TODO: paste the tables from `results/overall.csv`, `per_entity.csv`, `per_channel.csv`, `per_script.csv` after the Colab run.]**

| Model | Split A F1 | Split B F1 |
|---|---|---|
| Rules (channel-specific) | | |
| CRF | | |
| AfroXLMR | | |

## Ethical audit
See `03_ethical_audit.ipynb` **[to be added]**: gender and age requirements in ads, private names and contact data left
in text, performance gap between Latin-script and Amharic-script entities and between channels, and mitigations.

## Repository layout
```
.
├── 02_ner_models.ipynb          rules, CRF, AfroXLMR, evaluation  (runs in Colab)
├── 03_ethical_audit.ipynb       bias / privacy audit              [to be added]
├── scripts/
│   ├── collect_jobs.py          Telegram collector with PII masking
│   ├── pretag.py                rule-based pre-annotation
│   ├── build_corrections.py     verified batch annotations (LLM-assisted)
│   ├── apply_corrections.py     merge corrections into the sheet
│   └── to_bio.py                annotation sheet → BIO tags (ner_bio.jsonl)
├── data/
│   ├── jobs_raw_anonymized.csv  collected posts (anonymized)
│   ├── provenance.json          channels, dates, counts
│   ├── annotation_guidelines.md
│   ├── annotation_sheet.xlsx    final human-corrected labels
│   ├── corrections_batch1.csv
│   └── ner_bio.jsonl            model-ready data
├── results/                     metrics and predictions from the notebook
├── report/report.pdf
└── slides/presentation.pdf
```

## Reproduce

**1. Environment (local, for the data scripts)**
```bash
python -m venv venv
venv\Scripts\activate            # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
```

**2. Rebuild the model-ready data from the labeled sheet** (no Telegram access needed)
```bash
python scripts/to_bio.py data/annotation_sheet.xlsx      # writes data/ner_bio.jsonl
```

**3. Train and evaluate (Colab, T4 GPU)**
1. Put the project folder in Google Drive as `MyDrive/Extracting_Amharic_Job_Postings` (edit `PROJECT` in the first cell otherwise).
2. Open `02_ner_models.ipynb` in Colab, choose a GPU runtime, run all cells.
3. Tables and predictions are written to `results/`.

**4. (Optional) Re-collect the data.** Requires your own Telegram API credentials from https://my.telegram.org.
Results will differ because channels keep posting.
```powershell
$env:TG_API_ID = "<your id>"; $env:TG_API_HASH = "<your hash>"
# add public channel usernames to CHANNELS in scripts/collect_jobs.py
python scripts/collect_jobs.py
```
Never commit `*.session` or `.env` files. A session file is a login to your Telegram account.

## References
- J. O. Alabi, D. I. Adelani, M. Mosbach, D. Klakow, "Adapting Pre-trained Language Models to African Languages via
  Multilingual Adaptive Fine-Tuning," COLING 2022. (AfroXLMR)
- `seqeval` (entity-level evaluation) and `sklearn-crfsuite` (CRF).