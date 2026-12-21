"""
Pre-tag JOB_TITLE / COMPANY / LOCATION with simple rules, to speed up annotation.
YOU then correct the sheet by hand (that human-corrected sheet is the gold standard).

Run:  python scripts/pretag.py
In :  data/jobs_raw_anonymized.csv
Out:  data/annotation_sheet.csv   (open in Excel / Google Sheets, correct the 3 columns)
Multiple titles in one post are separated by ' ||| '.
"""
import re, pandas as pd

N_TARGET = 600
SEED = 42
DROP_CHANNELS = {"Ethiojob1Vacancy"}   # inspected: scam warnings, promotions, exam results (not job ads)

CITIES = ["አዲስ አበባ","አዳማ","ሀዋሳ","ሐዋሳ","ባህር ዳር","ባሕር ዳር","ደሴ","መቀሌ","ጅማ","ድሬዳዋ","ሐረር","ሀረር","ጎንደር",
          "ቢሾፍቱ","ደብረ ዘይት","ደብረ ብርሃን","ደብረ ማርቆስ","ሆሳዕና","አርባ ምንጭ","ሻሸመኔ","ሰበታ","ቡራዩ","ሞጆ","ሰመራ","ጅግጅጋ",
          "ነቀምቴ","ባሌ ሮቤ","ሸገር","ወላይታ ሶዶ","ዲላ","ሶዶ","አሰላ","ሀዋሳ","ኮምቦልቻ","ደብረ ታቦር","ጋምቤላ","አሶሳ","ሚዛን",
          "Addis Ababa","Adama","Hawassa","Bahir Dar","Dessie","Mekelle","Jimma","Dire Dawa","Harar","Gondar",
          "Bishoftu","Debre Birhan","Debre Markos","Hosaena","Arba Minch","Shashemene","Sebeta","Burayu","Mojo",
          "Semera","Jigjiga","Nekemte","Gambela","Assosa","Mizan","Dilla","Asella","Kombolcha"]
CITY_RE = re.compile("|".join(sorted(map(re.escape, set(CITIES)), key=len, reverse=True)))
COMPANY_RE = re.compile(r"[^\n]*\b(?:PLC|plc|P\.L\.C|S\.C|Bank|BANK|University|College)\b[^\n]*|[^\n]*(?:ኃ\.?\s?የተ|ባንክ|ዩኒቨርሲቲ|ኮሌጅ)[^\n]*")

def first_nonempty(lines): return next((l.strip() for l in lines if l.strip()), "")

def rules_afriwork(t):
    title = re.search(r"የስራው መጠሪያ:\s*(.+)", t)
    loc = re.search(r"የስራው ቦታ:\s*(.+)", t)
    lines = t.split("\n"); comp = ""
    for i, l in enumerate(lines):
        if "የተመዘገበ ድርጅት" in l:
            j = i - 1
            while j >= 0 and not lines[j].strip(): j -= 1
            comp = lines[j].strip() if j >= 0 else ""
            break
    city = loc.group(1).split(",")[0].strip() if loc else ""
    if city and city not in t: city = ""
    return (title.group(1).strip() if title else ""), comp, city, "afriwork_template"

def rules_hahu(t):
    lines = [l.strip() for l in t.split("\n") if l.strip() and not re.match(r"^-\s*-.*-\s*-$", l.strip())]
    title = lines[0] if lines else ""
    tags = [l for l in lines[:6] if l.startswith("#")]
    comp = tags[0].lstrip("#") if tags else ""
    loc = ""
    for tg in tags[1:]:
        c = tg.lstrip("#").replace("_", " ")
        if CITY_RE.fullmatch(c): loc = tg.lstrip("#"); break
    return title, comp, loc, "hahu_hashtags"

def rules_generic(t):
    items = re.findall(r"^\s*\d+[\.\)]\s*(.{3,80})$", t, flags=re.M)[:10]
    pos = re.findall(r"(?:Position|Job Title)\s*[:：]\s*(.+)", t)
    titles = " ||| ".join(dict.fromkeys(pos + items))
    m = COMPANY_RE.search(t); comp = m.group(0).strip()[:80] if m else ""
    c = CITY_RE.search(t); loc = c.group(0) if c else ""
    return titles, comp, loc, "generic_low_confidence"

def pretag(row):
    ch, t = row["channel"], row["text"]
    f = rules_afriwork if ch == "afriworkamharic" else rules_hahu if ch == "hahujobs" else rules_generic
    return pd.Series(f(t), index=["JOB_TITLE", "COMPANY", "LOCATION", "pretag_rule"])

if __name__ == "__main__":
    df = pd.read_csv("data/jobs_raw_anonymized.csv")
    print("Before:", df.channel.value_counts().to_dict())
    df = df[~df.channel.isin(DROP_CHANNELS)]
    other = df[df.channel != "afriworkamharic"]
    afri = df[df.channel == "afriworkamharic"].sample(n=max(0, N_TARGET - len(other)), random_state=SEED)
    sheet = pd.concat([afri, other]).sort_values("id").reset_index(drop=True)
    sheet = pd.concat([sheet, sheet.apply(pretag, axis=1)], axis=1)
    sheet["keep"] = 1      # set 0 if it is NOT a job ad
    sheet["notes"] = ""
    sheet.to_csv("data/annotation_sheet.csv", index=False, encoding="utf-8-sig")
    print(f"Wrote {len(sheet)} rows -> data/annotation_sheet.csv")
    for e in ["JOB_TITLE", "COMPANY", "LOCATION"]:
        print(e, "pre-filled per channel:", (sheet[e] != "").groupby(sheet.channel).mean().round(2).to_dict())