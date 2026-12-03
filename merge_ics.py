import os, sys, requests
from icalendar import Calendar

SOURCES = {
    "Airbnb": os.environ.get("ICS_AIRBNB", ""),
    "Booking": os.environ.get("ICS_BOOKING", ""),
    "AlohaCamp": os.environ.get("ICS_ALOHACAMP", ""),
    "Custom": "file:calendars/custom.ical",
}

def load(src):
    if src.startswith("file:"):
        return open(src[5:], "rb").read()
    r = requests.get(src, timeout=30)
    r.raise_for_status()
    return r.content

out = Calendar()
out.add("prodid", "-//My merged calendar//EN")
out.add("version", "2.0")
out.add("x-wr-calname", "All bookings")

seen, ok, failed = set(), [], []
tz_seen = set()
for name, src in SOURCES.items():
    if not src.strip():
        print(f"SKIP {name}: empty"); continue
    try:
        cal = Calendar.from_ical(load(src))
    except Exception as e:
        print(f"FAIL {name}: {e}"); failed.append(name); continue
    for tz in cal.walk("VTIMEZONE"):
        tzid = str(tz.get("TZID"))
        if tzid not in tz_seen:
            tz_seen.add(tzid); out.add_component(tz)
    for ev in cal.walk("VEVENT"):
        uid = f"{name}:{ev.get('UID')}"
        if uid in seen: continue
        seen.add(uid)
        ev["UID"] = uid
        ev.add("x-source", name)
        out.add_component(ev)
    ok.append(name)

if not ok:
    sys.exit("No source loaded, keeping the previous calendar")
if failed:
    print("WARNING, partial result, failed:", failed)

os.makedirs("public", exist_ok=True)
with open("public/merged.ics", "wb") as f:
    f.write(out.to_ical())