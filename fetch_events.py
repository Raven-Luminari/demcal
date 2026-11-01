#!/usr/bin/env python3
import os
import tempfile
import json
import urllib.request
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from recurring_ical_events import of
from icalendar import Calendar

ICS_URL = "https://calendar.google.com/calendar/ical/sanblewitt%40gmail.com/private-ccdfa7a78d5ec886891a89aa0c63e2d5/basic.ics"
TZ = ZoneInfo("Europe/London")
DAYS = 7
OUT = "/app/events.json"

now = datetime.now(TZ)
start_date = now.date()
end_date = start_date + timedelta(days=DAYS)

req = urllib.request.Request(ICS_URL, headers={'User-Agent': 'DemCal/1.0'})
with urllib.request.urlopen(req) as r:
    raw = r.read()

cal = Calendar.from_ical(raw)
items = []

for e in of(cal).between(start_date, end_date):
    summary = str(e.get('SUMMARY', 'Event'))
    location = str(e.get('LOCATION', '')) if e.get('LOCATION') else ''
    dtstart = e.get('DTSTART').dt
    
    is_all_day = False
    if isinstance(dtstart, datetime):
        event_dt = dtstart.astimezone(TZ)
        date_str = event_dt.strftime('%Y-%m-%d')
        hour = event_dt.hour % 12
        hour = 12 if hour == 0 else hour
        time_str = f"{hour}:{event_dt.strftime('%M')} {event_dt.strftime('%p').lower()}"
        sort_time = event_dt.hour * 60 + event_dt.minute
    else:  # All-day event
        is_all_day = True
        date_str = dtstart.strftime('%Y-%m-%d')
        time_str = "All day"
        sort_time = -1

    items.append({
        "date": date_str,
        "allDay": is_all_day,
        "time": time_str,
        "sortTime": sort_time,
        "title": summary,
        "location": location
    })

# Sort: Date -> All-Day first -> Time -> Title
items.sort(key=lambda x: (x['date'], 0 if x['allDay'] else 1, x['sortTime'], x['title']))

payload = {
    'generated': now.isoformat(),
    'days': DAYS,
    'events': items
}

# Write atomically with world-readable permissions (0644)
target_dir = os.path.dirname(os.path.abspath(OUT))
with tempfile.NamedTemporaryFile('w', dir=target_dir, delete=False, encoding='utf-8') as tf:
    json.dump(payload, tf, indent=2)
    temp_path = tf.name

os.chmod(temp_path, 0o644)
os.replace(temp_path, OUT)
print(f"Wrote {OUT} with {len(items)} events.")
