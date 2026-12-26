import asyncio
from contextlib import closing
import json
import sqlite3
import subprocess
import shutil
import os
import httpx
import psutil
from .catalog28 import DATA, DAY, open_readonly
from .confirm19 import read
from .engine import now_ms


def gpu():
    path = shutil.which("nvidia-smi")
    if not path:
        return None
    try:
        output = subprocess.check_output([path,"--query-gpu=utilization.gpu","--format=csv,noheader,nounits"],
            text=True,timeout=4,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return max(int(x) for x in output.splitlines())
    except (OSError,ValueError,subprocess.SubprocessError):
        return None


def resources(base=DATA):
    disk = shutil.disk_usage(base)
    ram = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=.2)
    return dict(cpu=cpu,ram=ram.percent,gpu=gpu(),free=disk.free,total=disk.total,
                rss=psutil.Process(os.getpid()).memory_info().rss)


def progress(p,base,at):
    if p==0:
        with closing(open_readonly(base/"strategy-forward"/"market.sqlite3")) as db:
            t,state = db.execute("select checked_at,state from study_progress").fetchone()
            start = db.execute("select started_at from study_protocol").fetchone()[0]
        # The writer may publish a new tick while the other probes are starting.
        age = now_ms()-t
        return dict(start=start,last=t,heartbeat=0<=age<180000,
                    stale=not json.loads(state)["fresh"] or not 0<=age<=5000)
    if p in (15,16,30):
        path = base/("phase15.sqlite3.phase15/study.sqlite3" if p==15 else "phase16/feed.sqlite3")
        if p==30:
            path = base/"phase30"/"lab.sqlite"
        with closing(open_readonly(path)) as db:
            start = db.execute("select started from "+("protocol" if p==15 else "config" if p==30 else "trial")).fetchone()[0]
            last,count,days = db.execute("select max(at),count(distinct minute),count(distinct minute/1440) from marks").fetchone()
        end = start+90*DAY if p==15 else None
        expected = max(1,(min(at,end or at)//60000-start//60000)+1)
        return dict(start=start,end=end,last=last,days=days,coverage=min(1,count/expected),
                    gaps=max(0,expected-count),stale=(not end or at<end) and (not last or at-last>180000))
    if p in (19,23):
        path = base/f"phase{p}"
        protocol = read(path/"protocol.json")
        if not protocol:
            raise ValueError("No protocol")
        release = protocol["release"]
        return dict(start=protocol["start"],end=protocol["end"],release=release,
                    stale=at>=release and not (path/"confirmation.json").exists())
    if p==24:
        with closing(open_readonly(base/"phase24"/"depth.sqlite")) as db:
            t,days = db.execute("select max(at),count(distinct at/86400000) from samples").fetchone()
        return dict(last=t,days=days,stale=not t or at-t>180000)
    return {}


def collectors(at,base=DATA):
    result = {}
    for p in (0,15,16,19,23,24,30):
        try:
            result[p] = progress(p,base,at)
        except (sqlite3.Error,OSError,ValueError,TypeError,KeyError):
            result[p] = dict(stale=True,missing=True)
    return result


async def health():
    async def probe(client,p):
        try:
            r = await client.get(f"http://127.0.0.1:{8763+p}/")
            return r.status_code==200 and "<title>Paper Desk" in r.text
        except httpx.HTTPError:
            return False
    at = now_ms()
    phases = [*range(15,28),29,30,35]
    async with httpx.AsyncClient(timeout=2,trust_env=False) as client:
        online,details,system = await asyncio.gather(
            asyncio.gather(*(probe(client,p) for p in phases)),
            asyncio.to_thread(collectors,at),asyncio.to_thread(resources))
    services = [dict(phase=0,online=details[0].get("heartbeat",False),**details[0])]
    for p,ok in zip(phases,online):
        services.append(dict(phase=p,online=ok,**details.get(p,{})))
    return dict(at=at,system=system,services=services)
