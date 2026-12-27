#!/usr/bin/env python3
"""Build tokens.json for the M3 guest guide from the Airbnb iCal export.

Env:
  ICAL  - Airbnb calendar export URL (GitHub secret AIRBNB_ICAL)
  OVR   - optional manual overrides (GitHub variable GUEST_OVERRIDES), e.g.
          "HMABC12345=2026-12-20; NODAR=2099-12-31"
Each entry: sha256("m3:"+CODE) -> [first_day, last_day] (Tbilisi dates, inclusive).
A link works as soon as the booking is in the calendar, until the end of check-out day.
"""
import os, re, sys, json, hashlib, urllib.request
from datetime import date, datetime, timedelta, timezone

TB = timezone(timedelta(hours=4))
today = datetime.now(TB).date()
OUT = "tokens.json"
KEEP_PAST_DAYS = 400
OPEN_BEFORE_DAYS = 800  # longer than anyone can book ahead, so the guide opens right after booking

def h(code): return hashlib.sha256(("m3:" + code.upper()).encode()).hexdigest()
def d8(s): return date(int(s[:4]), int(s[4:6]), int(s[6:8]))

url = os.environ.get("ICAL", "").strip()
if not url:
    sys.exit("AIRBNB_ICAL secret is not set")
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (m3-guide)"})
raw = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
if "BEGIN:VCALENDAR" not in raw:
    sys.exit("Response is not an iCal calendar")
text = re.sub(r"\r?\n[ \t]", "", raw)  # unfold lines

fresh = {}
for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
    m = re.search(r"details/([A-Z0-9]{8,12})", ev)
    s = re.search(r"DTSTART[^:\n]*:(\d{8})", ev)
    e = re.search(r"DTEND[^:\n]*:(\d{8})", ev)
    if not (m and s and e):
        continue
    fresh[h(m.group(1))] = [(d8(s.group(1)) - timedelta(days=OPEN_BEFORE_DAYS)).isoformat(), d8(e.group(1)).isoformat()]

old = {}
if os.path.exists(OUT):
    try: old = json.load(open(OUT)).get("t", {})
    except Exception: old = {}

t = {}
cut = (today - timedelta(days=KEEP_PAST_DAYS)).isoformat()
for k, v in old.items():  # keep finished stays as history (so old links stay "expired")
    if v[1] < today.isoformat() and v[1] >= cut:
        t[k] = v
t.update(fresh)  # current/future stays: iCal is the source of truth (cancellations drop out)

for part in re.split(r"[;,\n]+", os.environ.get("OVR", "")):
    if "=" not in part: continue
    code, until = (x.strip() for x in part.split("=", 1))
    code = re.sub(r"[^A-Za-z0-9]", "", code).upper()
    if not code or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", until): continue
    k = h(code)
    start = t[k][0] if k in t else today.isoformat()
    t[k] = [min(start, today.isoformat()), until]

# Hashed overrides kept in the repo (codes are not readable): {"<sha256 of m3:CODE>": "YYYY-MM-DD"}
if os.path.exists("overrides.json"):
    try:
        for k, until in json.load(open("overrides.json")).items():
            if re.fullmatch(r"[0-9a-f]{64}", k) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", until):
                start = t[k][0] if k in t else today.isoformat()
                t[k] = [min(start, today.isoformat()), until]
    except Exception as e:
        print("overrides.json ignored:", e)

t = dict(sorted(t.items()))
if t == old:
    print(f"No changes ({len(fresh)} bookings in iCal)")
    sys.exit(0)
json.dump({"v": 1, "updated": datetime.now(TB).isoformat(timespec="minutes"), "t": t}, open(OUT, "w"), separators=(",", ":"))
print(f"tokens.json updated: {len(fresh)} bookings in iCal, {len(t)} entries total")
