# Shared by inventory.py and extract_notes.py: how Anarchy Online versions and dates are written in the sources.
import re, os, html
from datetime import datetime

MONTHS = 'january february march april may june july august september october november december'.split()
MON = {m[:3]: i for i, m in enumerate(MONTHS, 1)}
DATE_WORDS = re.compile(r'(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})|(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*,?\s+(\d{4}))', re.I)
DATE_DOTS = re.compile(r'(?<![\d.])(\d{1,2})\.(\d{1,2})\.((?:20)?0\d|20[1-2]\d)(?![\d]|\.\d)')   # 08.02.02, Funcom's day.month.year
NO_YEAR = re.compile(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?!,?\s*\d{4})', re.I)
VERSION = re.compile(r'(?<![\d.v$£€])v?(1[1-8]\.\d{1,2}(?:\.\d{1,3}){0,2})(?![\d])(?!\s*(?:mb|kb|gb|%|pm|am|x\b|ms|sec|fps|meters?|m\b))', re.I)

def find_date(s):
    """The first date written in s, as YYYY-MM-DD, and s with it taken out (so 18.03.02 isn't read as a version)."""
    m = DATE_WORDS.search(s)
    if m:
        if m.group(1): mon, day, year = m.group(1), m.group(2), m.group(3)
        else: day, mon, year = m.group(4), m.group(5), m.group(6)
        try: return datetime(int(year), MON[mon[:3].lower()], int(day)).strftime('%Y-%m-%d'), s[:m.start()] + s[m.end():]
        except ValueError: pass
    # (not right after "from", "version" or "to": "Changes from 12.2.08 to 12.30" names a version, not 12 Feb 2008;
    # nor after "Version:" or a version and a dash: "Patch Version:12.2.09", "Changes from 12.2.08-12.2.09")
    m = next((x for x in DATE_DOTS.finditer(s)
              if not re.search(r'(?:(?:from|version|to|v)\s*:?|1[1-8]\.[\d.]*\d\s*-)\s*$', s[:x.start()], re.I)), None)
    if m:
        day, mon, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        year += 2000 if year < 100 else 0
        for d_, m_ in ((day, mon), (mon, day)):           # day.month.year, else month.day.year ("Update 11.15.01")
            try: return datetime(year, m_, d_).strftime('%Y-%m-%d'), s[:m.start()] + s[m.end():]
            except ValueError: pass
    return '', s

def versions(s):
    return [v for v in VERSION.findall(s) if not re.fullmatch(r'1[1-8]\.0?\d\.(?:19|20)\d\d', v)]

def range_starts(s):
    """Versions that start a range ("12.0 - 12.1", "Changes from 11.0 to 11.1", "18.8.20 -> 18.8.21"): the notes and
    any date belong to the version the range ends at."""
    return {m.group(1) for m in re.finditer(r'v?(1[1-8]\.[\d.]*\d)\s*(?:-|–|->|→|to)\s*v?1[1-8]\.\d', s, re.I)}

def norm(v):
    """(version, build): 18.00.00.03 -> 18.0 build 3; 13.23 -> 13.2.3 (the early numbering: 13.20-13.24 are builds
    of 13.2); 14.04 -> 14.0.4; 14.6.0 -> 14.6; a fourth number is the client build."""
    p = v.split('.')
    if len(p) == 2 and len(p[1]) == 2 and (p[1][0] == '0' or int(p[0]) <= 13):
        p = [p[0], p[1][0], p[1][1]]
    elif len(p) == 3 and len(p[1]) == 2 and int(p[0]) <= 13:
        p = [p[0], p[1][0], p[1][1], p[2]]      # 12.52.1, between 12.52 and 12.53: a build of 12.5.2
    p = [str(int(x)) for x in p]
    build = p[3] if len(p) > 3 else ''
    p = p[:3]
    while len(p) > 2 and p[-1] == '0': p.pop()
    return '.'.join(p), build

def lines_of(s):
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', s)
    s = re.sub(r'(?i)<b>(.*?)</b>', r'**\1**', s)
    s = re.sub(r'(?i)<(br|p|div|h\d|li|tr|td|table)\b[^>]*>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    return [re.sub(r'[ \t]+', ' ', l).strip() for l in s.split('\n') if l.strip()]

def ts_date(ts): return f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}'

def rows(path):
    return [l.rstrip('\n').split('\t') for l in open(path, encoding='utf-8')] if os.path.exists(path) else []

# A line that starts a set of notes: "Changes from 13.1 to 13.2", "Build Notes v13.4", "Version 17.1.2",
# "18.8.40 Update Release Notes", a weekday or a date ("Wednesday April 23rd 2003")
heading = re.compile(r'^\W*(?:changes from|build notes|patch notes|version|changes text|new changes with|changes\b|'
                     r'(?:server|client)?\s*(?:side )?(?:only )?update\b|1[1-8]\.\d[\d.]*\s*(?:update|preliminary|release|patch)|'
                     r'(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d)', re.I)
