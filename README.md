# Amharic Job-Post NER

Named entity recognition for **code-mixed Amharic job posts** from public Telegram channels.
Entities: `JOB_TITLE`, `COMPANY`, `LOCATION`.

Compares **rule-based**, **CRF** and **AfroXLMR** (`Davlan/afro-xlmr-base`) taggers, evaluated in-distribution
and **across channels**, with an ethical audit (bias, privacy, script gap) and proposed mitigations.

> Course: **ArIn7017** · Assignment 2 (Practical NLP System Project, Project 3) · Student: **Haileamlak Gashaw Alebachew, GSR0079/19** · Instructor: **Dr. Girma Neshir Alemneh (PhD)**
> Repository: **https://github.com/Hailion/amharic-job-post-ner**

## Data Source

**Type: self-collected**, annotated by the author.

| Item | Details |
|---|---|
| Method | Telegram API via Telethon (`scripts/collect_jobs.py`), **public channels only** |
| Channels | `afriworkamharic`, `sera7`, `hahujobs`, `Ethiojob1Vacancy` |
| Collection date | 20 December 2026 |
| Post date range | 28 July to 20 December 2026 (as recorded in `data/provenance.json`). Note: `afriworkamharic` covers only 5-20 Dec 2026 (the script stops at 1,000 posts per channel). |
| Collected | 1,091 unique posts after de-duplication (`data/jobs_raw_anonymized.csv`) |
| Annotated | 600 posts sampled for annotation (all non-template posts + a random sample of `afriworkamharic`), seed 42 |
| Final labeled set | 557 posts (`data/ner_bio.jsonl`): 917 `JOB_TITLE`, 438 `COMPANY`, 537 `LOCATION` mentions |
| Excluded | `Ethiojob1Vacancy` (not job ads: scam warnings, promotions, exam results) and 43 of the 600 sampled posts marked `keep = 0` in total (35 `sera7`, 7 `hahujobs`, 1 `afriworkamharic`). Reasons are in the `notes` column. |

Labeled posts per channel: `afriworkamharic` 486, `hahujobs` 45, `sera7` 26.

**Consent / permission.** Only publicly readable channel content was collected through the official API, with no private
chats or login-gated groups. No consent was requested from channel owners or from the people named in posts. This is a
limitation, see the ethical audit. Telegram author user IDs, usernames and profile metadata were not collected. However, names and other identifying information may appear in the post text.

**Anonymization at collection time.** Phone numbers, e-mail addresses, URLs and @handles are replaced by
`<PHONE>`, `<EMAIL>`, `<URL>`, `<HANDLE>`. **Names of private individuals are not masked** and may remain in post text.
The saved pre-release privacy audit record reports landline-like phone numbers in 7 baseline posts (8 matched regions), which it records as masked before release. It also reports zero residual matches for the selected email, landline, mobile, and honorific-name patterns in the final release. The original baseline file is not included in this repository, so these baseline findings cannot be independently re-verified from the released files. This does not guarantee removal of all personally identifying information.

**Use and license.** The posts belong to their original publishers. No separate dataset license is asserted. Do not assume that public availability grants permission to redistribute or commercially use the posts. For removal requests, contact haileamlakgashaw@gmail.com or open a GitHub issue.

### Annotation process
- Guidelines: `data/annotation_guidelines.md` (includes the consistency rules decided during annotation).
- Template posts (`afriworkamharic`, `hahujobs`) were **pre-filled by rules** (`scripts/pretag.py`) and corrected by hand.
  Comparison of the final annotations with the rule-generated pre-tags across 487 sampled `afriworkamharic` posts found 45 changed `JOB_TITLE` labels (9%), 12 changed `COMPANY` labels (2%), and no changed `LOCATION` labels.
- A batch of 61 free-text posts was **drafted with LLM assistance** and verified against the post text
  (`scripts/build_corrections.py`, `data/corrections_batch1.csv`). Every label string is checked to appear verbatim in its post.
- Final labels: `data/annotation_sheet.xlsx` → converted to token-level BIO tags by `scripts/to_bio.py`.
- **Inter-annotator agreement:** Not measured (single annotator). This is a limitation.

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

Entity-level micro F1. AfroXLMR is mean ± standard deviation over 4 seeds; the other models are deterministic.

| Model | Split A (random) | Split B (new channels) |
|---|---|---|
| Rules (channel-specific) | 0.876 | 0.556 |
| CRF | 0.856 | 0.064 |
| Rules (generic) | 0.461 | 0.135 |
| AfroXLMR | 0.851 ± 0.027 | 0.223 ± 0.121 (range 0.113 to 0.391) |

In-distribution, AfroXLMR, the CRF and the channel-specific rules are close. On new channels every model drops sharply.
AfroXLMR beats the CRF in all four runs but is unstable. The channel-specific rules were written for those channels,
so their Split B score is not a fair comparison.

## Ethical audit
Code: `notebooks/03_ethical_audit.ipynb`. It generates the detailed audit tables in `results/`. Selected aggregate tables are included in the repository.

- **Privacy:** the saved audit record reports landline matches in 7 baseline posts before masking and 0 matches in the final release. The original baseline is not included, so the baseline count cannot be independently re-verified. Names without an honorific are not covered.
- **Gender requirements:** of 957 `afriworkamharic` ads, 291 ask for women only and 103 for men only.
- **Script:** in Split A, job titles score 0.635 ± 0.076 in Amharic script and 0.813 ± 0.041 in Latin script.
- **Gender-restricted ads (AfroXLMR, Split A):** 0.873 ± 0.019 against 0.905 ± 0.017 for other ads, a small difference.
- **Invented employers:** on 12 Split B posts with no employer, AfroXLMR predicted one in 33% on average.

Proposed mitigations: label more channels and formats, review restricted ads by hand, show the source span for each
extracted company, and add an Amharic person-name detector before any wider release.

## Repository layout
```
notebooks/   02_ner_models.ipynb, 03_ethical_audit.ipynb, 04_demo.ipynb
scripts/     collect_jobs, pretag, build_corrections, apply_corrections, to_bio, privacy_mask
app.py       offline Gradio demo (uses a locally saved model)
tests/       test_privacy_mask.py (fabricated data only)
data/        posts, provenance, guidelines, annotation sheet, corrections, ner_bio.jsonl
results/     aggregate metrics and selected audit tables; predictions and detailed outputs are generated locally
```
`data/jobs_raw_masked.csv` is the audited release file; `jobs_raw_anonymized.csv` currently has the same content.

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
2. Open `notebooks/02_ner_models.ipynb` in Colab, choose a GPU runtime, run all cells.
3. Tables and predictions are written to `results/`.

   **Reproducibility note:** The notebooks contain saved outputs from the reported runs. The per-post file `results/predictions.jsonl` is generated locally by this notebook and is intentionally excluded from the repository because it contains source tokens and post-level annotations. The ethical-audit notebook depends on this file, so run this model notebook before running the audit. Model weights and checkpoints are not included; reproducing the AfroXLMR results requires rerunning training in Colab with a GPU.

**4. Run the interactive demo (optional).**
1. In Colab, open `notebooks/04_demo.ipynb`, choose a T4 GPU runtime, and run all cells. The notebook trains a demo model on the Split A training data if one has not already been saved, then stores it in `model_demo/` in the Drive project folder.
2. Copy or download that `model_demo/` folder into the project root on your computer. It is about 1 GB and is excluded from Git.
3. With the project environment from step 1 active, run:
   ```powershell
   python app.py
   ```
   The app runs locally and loads the saved model without downloading model files. Use **Confirm and save** to append reviewed fields to `private/demo_reviews.csv`; this local folder is excluded from Git.

**5. (Optional) Re-collect the data.** Requires your own Telegram API credentials from https://my.telegram.org.
Results will differ because channels keep posting.
```powershell
$env:TG_API_ID = "<your id>"; $env:TG_API_HASH = "<your hash>"
# add public channel usernames to CHANNELS in scripts/collect_jobs.py
python scripts/collect_jobs.py
```
**6. Audit and tests.** After completing step 3 and generating `results/predictions.jsonl`, run `python tests/test_privacy_mask.py` from the repository root. Then open `notebooks/03_ethical_audit.ipynb` in Colab or Jupyter and run its cells (CPU is sufficient).

Never commit `*.session` or `.env` files. A session file is a login to your Telegram account.

## References
- J. O. Alabi, D. I. Adelani, M. Mosbach, D. Klakow, "Adapting Pre-trained Language Models to African Languages via
  Multilingual Adaptive Fine-Tuning," COLING 2022. (AfroXLMR)
- `seqeval` (entity-level evaluation) and `sklearn-crfsuite` (CRF).

