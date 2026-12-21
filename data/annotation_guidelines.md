# Annotation guidelines: Amharic job-post NER

Entities: **JOB_TITLE**, **COMPANY**, **LOCATION**. Annotated by correcting `data/annotation_sheet.csv`
(rules pre-fill it; the human-corrected sheet is the gold standard).

## JOB_TITLE
- The name of the position being advertised, exactly as written (Amharic, English, or both together).
- Bilingual titles (`ስፓ ሬሴፕሽኒስት Spa Receptionist`) = one span.
- Posts with several positions: list each title, separated by ` ||| `.
- NOT a title: requirements, duties, education fields, salary, hashtags like `#business`.

## COMPANY
- The hiring organisation (company, bank, NGO, university, government office).
- Copy the name exactly as it appears in the post. Hashtag names (e.g. `hukaeb_trading_plc`) are kept without `#`.
- "Private employer" (`የግል አሰሪ`) or an unnamed employer: leave empty.
- NOT a company: the channel/platform name (afriworket.com, Telegram handles), recruiters' job counts.

## LOCATION
- The city/town where the job is located (`አዲስ አበባ`, `ደብረ ብርሃን`), not the country (`ኢትዮጲያ`).
- Use the work location, not the application office address.
- Subcity/area names: tag only if no city is given for the job.

## General rules
- Every exact mention of a corrected string is tagged in the post (done by `scripts/to_bio.py`).
- If the string you type does not appear verbatim in the text, the converter reports it: fix the spelling.
- Not a job ad (exam results, promotions, scam warnings): set `keep` to 0.
- Write unclear cases in `notes` and decide consistently.
- Second annotator: label 60 random posts independently, then compute Cohen's kappa / entity-level F1 agreement.

## Decisions made during annotation (consistency rules)

1. **Amharic prefixes stay inside the span.** Prefixes such as የ, ለ, በ attach to the next word
   (`በአዲስ አበባ ጤና ቢሮ`, `የሀይኔኬን ኢትዮጵያ`). Tokens are whitespace/punctuation based, so the whole token is tagged.
   Limitation: no morphological segmentation (future work).
2. **Employer named only in the body.** If the header says private employer (`የግል አሰሪ`) but the description names
   the hirer ("Zion real estate is seeking…"), tag that name as COMPANY. If no name appears anywhere, leave COMPANY empty.
3. **Parent organisation.** "Operating under Wana Gebeya": tag the named parent, and write it in `notes`.
4. **Person vs. business.** A business named after a person (`Tsion Bakery`) is a COMPANY. A bare personal name is not
   tagged (no PERSON label in this project).
5. **Nested names.** List the full name first, then the shorter form, separated by ` ||| `
   (`የአዲስ አበባ ንግድ ሥራዎች ድርጅት ብርሃን የምግብ ማቀነባበሪያ ፋብሪካ ||| የአዲስ አበባ ንግድ ሥራዎች ድርጅት`).
   A city inside an organisation's name is not a job LOCATION.
6. **Several positions in one post.** One entry per title; remove numbering (`1.`) and vacancy counts (`— 2`).
   Bilingual titles written as two versions are listed as two titles, without brackets.
7. **Location.** Work location only: not the registration/application office. Area names (e.g. `ኮተቤ`, `በመገናኛ`) only when
   no city is given. Abbreviations such as `አ/አ` are tagged as written. Hashtag forms (`Addis_Ababa`) are tagged as written.
8. **Recruiter and employer.** When a commission recruits for an authority, both organisation names are tagged COMPANY.
9. **Platform names are not companies** (afriworket.com, channel names, and the `#hahujobs` hashtag).
10. **Not a job ad / no extractable entity** (channel promotions, CV-service adverts, scholarships, greetings,
    scam warnings, fragments, stubs pointing to an image): set `keep = 0` and give the reason in `notes`.
11. **Annotation assistance (disclose in the report).** Template posts were pre-filled by rules (`scripts/pretag.py`)
    and then corrected by hand. A batch of 61 free-text posts was drafted with LLM assistance
    (`scripts/build_corrections.py`, `data/corrections_batch1.csv`) and verified by the annotator against the text.