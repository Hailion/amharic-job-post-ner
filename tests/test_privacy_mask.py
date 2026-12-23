"""Run with:  python tests/test_privacy_mask.py     (uses only FABRICATED numbers and names)"""
import sys; sys.path.insert(0, "scripts")
from privacy_mask import mask_text, mask_tokens, TOK, scan_series, PATTERNS
import re
M = mask_text
# --- must be masked ---
for s in ["ደውሉ 011 000 00 01", "tel 0110000001", "011-0-00-00-01", "+251 11 000 0001", "251110000001",     # Addis landlines
          "046 000 0001", "058-000-0001", "022 000 0001",                                                       # other cities
          "0900000001", "+251 900 000 001", "0700000001"]:                                                      # mobiles
    assert "<PHONE>" in M(s), f"not masked: {s!r}"
assert M("a@b.example.com") == "<EMAIL>"
assert "<PERSON>" in M("አቶ ሰላም ዋለ ይደውሉ") and "<PERSON>" in M("Mr. Example Name wrote")
# --- must NOT be masked (false-positive guards) ---
for s in ["ደሞዝ 15,000 ብር", "ደሞዝ 12000", "ብዛት 2000", "ዓ.ም 2019", "December 22nd, 2026", "CGPA 3.5 እና 2.7", "ከ 25- 40 ዓመት", "ስራ ቁጥር 011",
          "9138", "ኢንጅነር ሰላም", "Dr Example", "10,000-15,000", "20-35 ዓመት", "ቁጥር 12345678901234567"]:
    assert M(s) == s, f"false positive: {s!r} -> {M(s)!r}"
# --- idempotency and placeholders survive ---
x = "ደውሉ 0110000001 ወይም <PHONE> እና <URL> <HANDLE> አቶ ሰላም ዋለ"
assert M(M(x)) == M(x) and "<URL>" in M(x) and "<HANDLE>" in M(x)
# --- token-count-preserving masking keeps alignment ---
t = "ስልክ 011 000 00 01 አዲስ አበባ"; toks = [m.group() for m in TOK.finditer(t)]
nt = mask_tokens(t, toks); assert len(nt) == len(toks) and nt[0] == "ስልክ" and nt[-2:] == ["አዲስ", "አበባ"] and set(nt[1:-2]) == {"<PHONE>"}
assert mask_tokens(t, toks[:-1]) is None            # misaligned input is refused, not guessed
# --- scan reports ids and shapes but never the number ---
r = scan_series(["ስልክ 0110000001", "no number"], ["a", "b"])
assert r["landline"]["ids"] == ["a"] and list(r["landline"]["shapes"]) == ["dddddddddd"] and "0110000001" not in str(r)
print("all privacy_mask tests passed")
