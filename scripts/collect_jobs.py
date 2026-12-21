"""
Collect Amharic job-vacancy posts from PUBLIC Telegram channels (for NER:
JOB_TITLE, COMPANY, LOCATION).

Setup:
  pip install telethon pandas
  api_id / api_hash from https://my.telegram.org
  Env vars: TG_API_ID, TG_API_HASH  (first run asks for phone + login code)

Run:  python scripts/collect_jobs.py
Outputs (data/):
  jobs_raw_anonymized.csv   id, channel, date, text   (phones/emails/URLs/@handles masked)
  provenance.json           channels, date range, counts, language mix per channel
Nothing about people (user ids, usernames, profile data) is stored.
"""
import os, re, json, asyncio, datetime as dt
import pandas as pd
from telethon import TelegramClient

# ---- EDIT THESE ---------------------------------------------------------
CHANNELS = [
    "afriworkamharic", "sera7", "hahujobs", "Ethiojob1Vacancy"
]
MAX_POSTS_PER_CHANNEL = 1000
START_DATE = dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc)
MIN_ETHIOPIC_RATIO = 0.25   # job posts mix Amharic + English, so keep mixed posts
MIN_CHARS = 60
OUT_DIR = "data"
# -------------------------------------------------------------------------

PHONE = re.compile(r"(\+?251[\s-]?|0)[79](?:[\s-]?\d){8}")
URL = re.compile(r"https?://\S+|t\.me/\S+|www\.\S+|bit\.ly/\S+", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
HANDLE = re.compile(r"@\w+")

def anonymize(t):
    t = EMAIL.sub("<EMAIL>", t)
    t = PHONE.sub("<PHONE>", t)
    t = URL.sub("<URL>", t)
    t = HANDLE.sub("<HANDLE>", t)
    return re.sub(r"[ \t]+", " ", t).strip()

def ethiopic_ratio(t):
    letters = [c for c in t if c.isalpha()]
    return sum("\u1200" <= c <= "\u137F" for c in letters) / len(letters) if letters else 0.0

async def main():
    assert CHANNELS, "Add public channel usernames to CHANNELS first."
    os.makedirs(OUT_DIR, exist_ok=True)
    client = TelegramClient("session", int(os.environ["TG_API_ID"]), os.environ["TG_API_HASH"])
    await client.start()
    rows, stats = [], {}
    for ch in CHANNELS:
        seen = kept = 0; ratios = []
        try:
            async for m in client.iter_messages(ch, limit=MAX_POSTS_PER_CHANNEL):
                if m.date < START_DATE: break
                seen += 1
                txt = anonymize(m.message or "")
                if len(txt) < MIN_CHARS: continue
                r = ethiopic_ratio(txt); ratios.append(r)
                if r >= MIN_ETHIOPIC_RATIO:
                    rows.append(dict(channel=ch, date=m.date.date().isoformat(), text=txt)); kept += 1
        except Exception as e:
            print(f"Skipping {ch}: {e}")
        stats[ch] = dict(posts_seen=seen, kept=kept,
                         mean_ethiopic_ratio=round(sum(ratios)/len(ratios), 2) if ratios else None)
        print(ch, stats[ch])
    df = pd.DataFrame(rows).drop_duplicates(subset="text").reset_index(drop=True)
    df.insert(0, "id", range(len(df)))
    df.to_csv(f"{OUT_DIR}/jobs_raw_anonymized.csv", index=False, encoding="utf-8-sig")
    json.dump(dict(
        data_type="self-collected",
        method="Telethon (Telegram API), public channels only; anonymized at collection",
        collected_on=dt.date.today().isoformat(),
        post_date_range=[df["date"].min(), df["date"].max()] if len(df) else None,
        channels=stats, total_after_dedup=len(df),
        per_channel_after_dedup=df["channel"].value_counts().to_dict() if len(df) else {},
        masked=["phone numbers", "emails", "URLs", "@handles"],
        not_stored=["user ids", "usernames", "profile data"],
    ), open(f"{OUT_DIR}/provenance.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"\nSaved {len(df)} unique posts. Next: annotate entities.")

asyncio.run(main())
