"""Builds data/corrections_batch1.csv: LLM-assisted annotations for 61 free-text posts (sera7-style),
keyed by a text snippet. VERIFIES that every annotated string appears verbatim in the matched post.
Reads the annotation sheet (.csv or .xlsx) via to_bio.load_sheet. Run from the project root:
    python scripts/build_corrections.py
The output was merged into the sheet once with scripts/apply_corrections.py (historical record)."""
import sys, pandas as pd
sys.path.insert(0, "scripts")
from to_bio import tag_row, load_sheet
S = " ||| "
def L(*x): return S.join(x)
E = []  # (snippet, expected_matches, keep, titles, companies, locations, note)
def add(snip, n, keep, t="", c="", l="", note=""): E.append((snip, n, keep, t, c, l, note))

add("ብርሃን የምግብ ማቀነባበሪያ ፋብሪካ በሚከተሉት", 1, 1,
    L("ጀማሪ ሚክሰር ኦፕሬተር","ጀማሪ ቅርጽ ማውጫ ኦፕሬተር","የምርት ሠራተኛ 1 ለኦቨን አቅራቢ","መካከለኛ ማኮፈሻ ኦፕሬተር","ዳቦ ጫኝና ክሬት አውራጅ ሠራተኛ 1","ዳቦ ቆጣሪ እና ደርዳሪ ሠራተኛ 1","መለዋወጫ ዕቃ ስቶር ኪፐር","ሁለገብ የጥገና እና እድሳት ባለሙያ","ረዳት ሁለገብ የጥገና እና እድሳት ባለሙያ"),
    L("የአዲስ አበባ ንግድ ሥራዎች ድርጅት ብርሃን የምግብ ማቀነባበሪያ ፋብሪካ","የአዲስ አበባ ንግድ ሥራዎች ድርጅት","ብርሃን የምግብ ማቀነባበሪያ ፋብሪካ"),
    "ኮተቤ", "multi-position list; nested company names; Addis Ababa only inside company name")
add("ከዜሮ አመት ጀምሮ የወጡ የስራ ማስታወቂያዎች", 1, 1,
    L("አካውንታንት/ማርኬቲንግ","ሹፌር","ስልክ ኦፕሬተር እና ጉዳይ አስፈፃሚ","መኪና አጣቢ","ሽያጭ ሰራተኛ","ኢንጅነሪንግ በሁሉም ዘርፍ","የባስ ትኬት ቆራጭ","ሞተረኛ","ማናጀር /ሱፐረባይዘር","ካሼሪ/ሪሴብሽን","ፅዳት እና ተላላኪ ለባንክ","ጫኝና አውራጅ","ጫማ ፋብሪካ ሁለገብ","እስፖንጅ ፋብሪካ ሁለገብ","ወረቀት ፋብሪካ ሁለገብ","ከረሜላ እና ብስኩት ፋብሪካ በሁለገብ","ለስላሳ ፋብሪካ"),
    "", "", "aggregator list, no employer named; office address not tagged")
add("ኦቪድ ሆልዲንግስ", 1, 1,
    L("የቀን ሠራተኛ","Daily Laborer","ረዳት አናጺ","Assistant Carpenter","ዋና አናጺ","Main Carpenter"),
    L("ኦቪድ ሆልዲንግስ","OVID Holdings"), "በመገናኛ", "area given, no city; prefix በ kept inside span")
add("Engilsh መምህር", 1, 1,
    L("Engilsh መምህር","ስልክ ኦፕሬተር ለNGO","ስልክ ኦፕሬተር ለድርጅት(ለፋብሪካ)","ሪሴብሽን ለሆቴል","ሻይ ቅጠል ማሸግ","ነርስ","የሒሳብ ሰራተኛ","አካውንቲግ","ማናጅመንት","መረጃ ሰብሳቢ","ኢኮኖሚክስ","ለጠበቃ ቢሮ ፀሀፊ","ካሸር","ፍብሪካ ለይ ማሸግ"),
    "", "", "aggregator list, no employer")
add("ምርትዎን ወይም ድርጅትዎን በታዋቂው", 1, 0, note="ad space")
add("እስተሽነሪ ቤት", 1, 1,
    L("ኢኮኖሚክስ","እስተሽነሪ ቤት ፀሀፊ","ብርጭቆ ፍብሪካ","ስልክ ኦፕሬተር (ለንግድ ድርጅት)","ሪሴብሽን/ለአጀንሲ","ጉ/ማስፈፀም","ቸኮሌት ፍብሪካ","የሒሳብ ሰራተኛ","አንፖል ፍብሪካ","ሽያጭ(outdor)","ሴልስ ፕሮሞሽን","ሱፐር ማርኬት ሽያጭ","ቢዝነስ ማናጅመንት","ሪሴፕሽን","ትኬተር/ለባስ","ኦፕሬተር/ለውጭ ድርጅት","ማርኬቲንግ ማናጅመንት","ለስላሳ ፋብሪካ"),
    "", "አ/አ", "aggregator list; አ/አ = Addis Ababa")
add("መንገግዶች አስተዳደር", 1, 1, "", L("ኢትዮጵያ መንገግዶች አስተዳደር","ለኢትዮጵያ መንገዶች አስተዳደር"), "", "no title in post; company spelled two ways")
add("ክኒሊክ ላይ እሪሴብሽን", 1, 1,
    L("ሽያጭ","ሹፌር","ጉዳይ ማስፈፅም","ክኒሊክ ላይ እሪሴብሽን","ቸኮሊት ፋብሪካ","ማርኬቲግ","አካውቲግ","መስተግዶ","ለውጪ ድርጅት ኦፕሪተር","ኢዱስትሪ ላይ ተላላኪ","ተላላኪ","ሆቴል ሱፐርቫይዘር","ወይተር ዳልቨር","ዋና እና እረዳት ሼፍ","ካሸር","እሪሴብሽን","ሻምቦ አጣቢ"),
    "", "አ/አ", "aggregator list, no employer")
add("Yango by", 1, 1, L("የስካውት","የመኪና ሹፌር"), L("Yango by መልከ","Yango"), "ባህር ዳር", "")
add("Hawassa University Job Vacancy", 1, 1,
    L("Clinical Pharmacy Specialist I","ክሊኒካል ፋርማሲ ፕሮፌሽናል ስፔሻሊስት I","Pharmaceutical Supply Chain Specialist I","ፋርማሲዩቲካል ሰፕላይ ቼይን ፕሮፌሽናል ስፔሻሊስት I","Surgical Nurse Specialist I","ቀዶ ህክምና ነርስ ፕሮፌሽናል I","Biomedical Engineer","ባዮሜዲካል ኢንጂነር","Physiotherapy Specialist I","ፊዚዮቴራፒ ፕሮፌሽናል ስፔሻሊስት I","Speech and Language Therapy Specialist","ስፒችና ላንጉጅ ቴራፒ ፕሮፌሽናል","Level 4 Health Informatics Technician II","ደረጃ 4 ሄልዝ ኢንፎርማቲክስ ቴክኒሽያን II","Level 4 Biomedical Equipment Technician","ደረጃ 4 ባዮሜዲካል መሳሪያዎች ቴክኒሽያን","Level 4 Autoclave Sterilization Technician","ደረጃ 4 አውቶክሌቭ ስትሪላይዜሽን ቴክኒሽያን","Level 4 Optometry Technician","ደረጃ 4 ኦፕቶሜትሪ ቴክኒሽያን"),
    "Hawassa University", "", "English + Amharic version of each title listed separately")
add("ስራ ለማግኘት የመጀመሪያው እርምጃ ጥሩ CV ነው", 2, 0, note="CV service ad")
add("ፕሮፌሽናል CV፣ Cover Letter እና Motivation Letter", 1, 0, note="CV service ad")
add("ለክህሎት ኢትዮጵያ ስታርታፖች", 1, 0, note="not a job ad")
add("One Million Prompters", 1, 0, note="free course ad")
add("ኅዳር 21/2019", 1, 0, note="stub, details in image, no entities")
add("ኅዳር 22/2019", 1, 0, note="stub, details in image, no entities")
add("ኅዳር 8/2019", 1, 0, note="stub, details in image, no entities")
add("አባይ ቲቪ", 1, 1, "", "አባይ ቲቪ", "", "voice-acting casting call; no job title")
add("በትልቁ የስራ እና የትምህርት ዕድል ቻናል ላይ ማስታወቂያ", 1, 0, note="ad space")
add("ሰንፔር ህንፃ", 1, 0, note="tail fragment, no entities")
add("ኅብር ኮንስትራክሽን ኮርፖሬሽን", 1, 1, "ቢሮ መሐንዲስና ቡድን አስተባባሪ", "ኅብር ኮንስትራክሽን ኮርፖሬሽን", "", "work place is 'project'; registration city not tagged")
add("Make sure to search the right address", 1, 0, note="channel notice")
add("ፌስቡክ እና ቴሌግራም ላይ ማስታወቂያ ማስተዋወቅ", 1, 0, note="ad")
add("በቴሌግራም፣ ፌስቡክ እና ዌብሳይት ላይ ማስታወቂያ ማስተዋወቅ", 1, 0, note="ad")
add("በ19 ክፍት የስራ መደቦች", 1, 0, note="no employer or titles")
add("የኢንዱስትሪ ፓርኮች ልማት ኮርፖሬሽን", 1, 1, "የኢንዱስትሪ ፍሳሽ አያያዝ ቡድን መሪ", "የኢንዱስትሪ ፓርኮች ልማት ኮርፖሬሽን", "ሀዋሳ ልዩ ኢኮኖሚ ዞን", "")
add("የፌዴራል ሲቪል ሰርቪስ ኮሚሽን ለመንግስት ግዥና", 2, 1, "", L("የፌዴራል ሲቪል ሰርቪስ ኮሚሽን","ለመንግስት ግዥና ንብረት ባለሥልጣን"), "", "recruiter + employer both tagged; no titles in text")
add("ሀይኔኬን", 1, 1, L("የፋይናንስ ምረቃ ሰልጣኞች ፕሮግራም","Finance Graduate Trainee Program"), L("የሀይኔኬን ኢትዮጵያ","Heineken Ethiopia"), L("በበደሌ","በሐረር","በቂሊንጦ"), "prefix በ kept inside span")
add("እሌኒ መሐሙድ መታሰቢያ ሆስፒታል", 1, 1, "የጤና ባለሙያዎች", "እሌኒ መሐሙድ መታሰቢያ ሆስፒታል", "", "")
add("mute ስላደረጋችሁ", 1, 0, note="channel promo")
add("Manager, IT Service Management", 1, 1, L("Manager, IT Service Management","Senior Credit and Financing Analyst"), L("አማራ ባንክ","አማራባንክ","AmharaBank"), "", "")
add("Animal Science / Production", 1, 1,
    L("Animal Science / Production","Civics and Ethical Education","Computer Science","Agri-Business and Value Chain","Rural Development / Agricultural Extension","Agricultural Economics","Agricultural Machinery and Equipment Operation and Maintenance","Animal Health"),
    "የሥራና ክህሎት ሚኒስቴር", "", "vacancies are fields of study")
add("Guys, you should share our post", 1, 0, note="channel promo")
add("ሳይንስና ቴክኖሎጂ ዩኒቨርሲቲ ከዚህ በታች", 1, 1, "", "ለአዲስ አበባ ሳይንስና ቴክኖሎጂ ዩኒቨርሲቲ", "", "no titles in text")
add("ሚድሮክ ጎልድ ማይን", 1, 1,
    L("Mine Engineer","Geologist","Mineral Processing & Metallurgy Engineer","Chemical Engineer","Mechanical Engineer","Automotive Engineer/Technologist","Auto Electrical Engineer","Electrical Engineer","Industrial Safety Engineer","Human Resource Officer","Accountant","Chemist","Surveying Engineer","Environmental Engineer"),
    L("ሚድሮክ ጎልድ ማይን PLC","ሚድሮክ ጎልድ ማይን ኃ.የተ.የግ.ማ"), L("መተከል","ጎሎል"), "")
add("lion_security_service_plc", 1, 1, "ጥበቃ", "lion_security_service_plc", "", "hashtag without #; office address not tagged")
add("ድርጅቱ ከታች በተጠቀሰው ክፍት የስራ መደብ", 1, 0, note="no entities")
add("ፋዌ ኢትዮጵያ", 1, 0, note="scholarship, not a job")
add("እስከ October 30, 2026 ድረስ ማመልከት", 1, 0, note="fragment")
add("ዛሬ 500-1000 ሰዉ ያስፈልገናል", 1, 0, note="channel promo")
add("Addis Ababa City Administration Construction Design", 1, 1,
    L("የቅድመ ዲዛይን ጥንት ቡድን መሪ","ዲዛይን ዝግጅት ቡድን መሪ","ሲኒየር ዲዛይን ዝግጅት ስትራክቸራል እንጅነር","ሲኒየር ዲዛይን ዝግጅት አርክቴክት","ዲዛይን ግምገማ ማጽደቅና ውል አስተዳደር ቡድን መሪ","የኮንስትራክሽን ማሽን ኦፕሬተር III","ታወር ክሬን ኦፕሬተር","ሲኒየር የሰው ሀብት ልማትና የሰራተኛ ስራ አፈጻጸም ምዘና ክትትል ኦፈሰር","ሊድ የሰው ሀብት አስተዳደር መረጃ ኦፈሰር","የሰራተኛ ሪከሮድና ምሀደር ስልትን III","የግንባታ ግብአት ምዝገባና ቁጥጥር ኦፈሰር III"),
    "Addis Ababa City Administration Construction Design Construction and Consulting", "", "city only inside company name")
add("ድርጅታችን ባለው ክፍት መደብ ላይ", 1, 0, note="no entities")
add("Federal_civil_service_commission", 1, 1, "የህግ ባለሙያ IV", "Federal_civil_service_commission", "Addis_Ababa", "hashtag forms")
add("አዲሱን ዓመት ምክንያት", 1, 0, note="channel promo")
add("ኢንተርፕራይዛችን ባሉት ክፍት የሥራ መደቦች", 1, 0, note="no entities")
add("ቅድስት ኪዳነምህረት ቤተክርስቲያን", 1, 0, note="application instructions only")
add("ማመልከቻው የሚጠናቀቀው ጥቅምት 1", 1, 0, note="application instructions only")
add("NOHA Erasmus Mundus", 1, 0, note="scholarship")
add("DAAD", 1, 0, note="scholarship")
add("በአዲስ አበባ ጤና ቢሮ ለጤና ባለሙያዎች", 1, 1,
    L("ለየክፍለ ከተማ ወላጆች የምክርና አቅም ግንባታ (ፓረንታል ኮቺንግ) አገልግሎት ድጋፍና ክትትል ባለሙያ III","ለወረዳ ወላጆች የምክርና አቅም ግንባታ(ፓረንታል ኮቺንግ) አገልግሎት ድጋፍና ክትትል ሱፐርቫይዘር","ለጽዳት ሠራተኛ III","Regional TB Laboratory System Strengthening & EQA Manager"),
    "በአዲስ አበባ ጤና ቢሮ", "", "prefixes ለ and በ kept inside span")
add("ባወጣነው ማስታወቂያ መሰረት ለማመልከት", 1, 0, note="link clarification")
add("ሚከተሉትን ዝርዝሮች መከተል", 1, 0, note="application instructions only")
add("ለመላው የክርስትና እምነት ተከታዮች", 1, 0, note="greeting")
add("ድራፍት ፐርሰን", 1, 1, L("ሲቪል መሐንዲስ / አካውንቲንግ ኤክስፐርት","ድራፍት ፐርሰን","አርክቴክት"), "", "አዲስ አበባ", "employer not named")
add("ነጻ ስልጠና ለወጣቶች", 1, 0, note="training, not a job")
add("ማሳሰቢያ ለተወዳዳሪዎች", 1, 0, note="registration notice only")
add("እንኳን ለአዲሱ ዓመት በሰላም አደረሳችሁ", 1, 0, note="greeting")
add("የወጣበት ቀን መስከረም 3, 2019", 1, 0, note="fragment")
add("ቻይና ኮሙኒኬሽን ኮንስትራክሽን", 1, 1,
    L("ኤክስካቫተር ኦፐሬተር","ሮለር ኦፐሬተር","ሎደር ኦፐሬተር","ግሬደር ኦፐሬተር","ዶዘር ኦፐሬተር","የ ገልባጭ አሽከርከሪ","ውሃ ቦቲ አሽከርከሪ"),
    L("ቻይና ኮሙኒኬሽን ኮንስትራክሽን ኮምፒኒ","CCCC"), "ቢሾፍቱ", "")

df = load_sheet()
rows, bad = [], 0
for snip, n, keep, t, c, l, note in E:
    m = df[df.text.str.contains(snip, regex=False)]
    if len(m) != n:
        print(f"!! snippet matched {len(m)} rows (expected {n}): {snip[:40]!r}"); bad += 1; continue
    for _, r in m.iterrows():
        if keep:
            spans = [(e, [s.strip() for s in v.split("|||") if s.strip()]) for e, v in [("JOB_TITLE", t), ("COMPANY", c), ("LOCATION", l)]]
            spans = [(e, sorted(v, key=len, reverse=True)) for e, v in spans]
            _, _, missing = tag_row(r["text"], spans)
            for e, s in missing: print(f"!! id {r['id']} {e} not found/overlapped: {s!r}"); bad += 1
        rows.append(dict(id=r["id"], channel=r["channel"], JOB_TITLE=t, COMPANY=c, LOCATION=l, keep=keep, notes=note))
out = pd.DataFrame(rows).drop_duplicates("id")
out.to_csv("data/corrections_batch1.csv", index=False, encoding="utf-8-sig")
print(f"{len(out)} rows written | keep=1: {(out.keep==1).sum()} keep=0: {(out.keep==0).sum()} | problems: {bad}")