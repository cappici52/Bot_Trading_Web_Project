"""Only local timestamps. Never infer that lack of observations proves a network fault."""
import os
import sqlite3
import subprocess
from datetime import datetime
from contextlib import closing
from .history29 import ROOT
from .strategy_forward import open_readonly

MINUTE = 60000
EVENTS = """
$ErrorActionPreference='Stop'
Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Winlogon';Id=7001,7002;StartTime=(Get-Date).AddDays(-120)} -MaxEvents 1000 |
ForEach-Object { "$($_.Id) $(([DateTimeOffset]$_.TimeCreated).ToUnixTimeMilliseconds())" }
"""


def sessions():
    if os.name!="nt":
        return []
    try:
        raw = subprocess.check_output(["powershell.exe","-NoProfile","-NonInteractive","-Command",EVENTS],
            stderr=subprocess.DEVNULL,timeout=18,creationflags=subprocess.CREATE_NO_WINDOW,text=True)
        pairs = []
        off = None
        for line in reversed(raw.splitlines()):
            code,t = map(int,line.split())
            if code==7002:
                off = t
            elif off is not None and code==7001:
                pairs.append((off,t))
                off = None
        return pairs
    except (OSError,ValueError,subprocess.SubprocessError):
        return []


def classify(minutes,events,disconnects,recorded):
    rows = []
    for a,b in zip(minutes,minutes[1:]):
        if b<=a+1:
            continue
        start,end = (a+1)*MINUTE,b*MINUTE
        match = next(((lo,hi) for lo,hi in events if abs(lo-start)<=120000 and 0<=end+MINUTE-hi<=900000),None)
        kind = "session" if match else "unknown"
        if not match:
            if any(start-2*MINUTE<=t<end for t in disconnects):
                kind = "feed"
            elif any(start-2*MINUTE<=t<end and reason=="waiting" for t,reason in recorded):
                kind = "waiting"
        rows.append(dict(start=start,end=end,minutes=b-a-1,kind=kind,
                         login=match[1] if match else None))
    return dict(total=sum(x["minutes"] for x in rows),rows=rows[::-1])


def report(base=ROOT.parent):
    events = sessions()
    out = dict(events=bool(events))
    feed = []
    path = base/"phase16"/"service.log"
    if path.exists():
        for line in path.read_text(encoding="utf8",errors="replace").splitlines():
            if "Binance public feed disconnected" in line:
                try:
                    feed.append(int(datetime.strptime(line[:19],"%Y-%m-%d %H:%M:%S").timestamp()*1000))
                except ValueError:
                    continue
    for phase,file in [("15","phase15.sqlite3.phase15/study.sqlite3"),("16","phase16/feed.sqlite3")]:
        try:
            with closing(open_readonly(base/file)) as db:
                minutes = [r[0] for r in db.execute("SELECT DISTINCT minute FROM marks ORDER BY minute")]
                records = db.execute("SELECT started,reason FROM gaps").fetchall() if phase=="15" else []
            if minutes:
                out[phase] = classify(minutes,events,feed if phase=="16" else [],records)
        except sqlite3.Error:
            continue
    return out
