"""TALON print tracker: one data file -> web page, PDF, calendar (.ics) and JSON for a calendar agent.

Source of truth: prints/queue.json (jobs in print order: file, material, presets, slicer hours, cool-down, status,
real start/finish times). This script computes the timeline and writes site/prints/:
  index.html  the tracker page (served at https://talon-sensor-shoe.vercel.app/prints/)
  TALON_print_plan.pdf  the same page as a PDF (Chrome headless)
  schedule.ics  one event per remaining print (alarms: 10 min before start, and when it is cool enough to remove)
  queue.json  the computed schedule, for agents
  thumbs/job_N.png  the 3D preview Bambu Studio saved inside each .3mf (the image you see when you open the file)

Usage:
  python3 scripts/print_tracker.py                 rebuild everything
  python3 scripts/print_tracker.py start 2 [11:40] job 2 started now (or at that time today / an ISO time)
  python3 scripts/print_tracker.py done 2 [18:05]  job 2 finished now (or at that time)
  add --push to commit and push (the Vercel site redeploys from GitHub)
Timeline rule: a job's slot = slicer hours, then its cool-down before removal, then a changeover (remove, clean plate,
send the next file). Jobs without a real start follow the previous slot, or planned_next_start if that is later.
"""
import datetime as dt, html, json, os, subprocess, sys, zipfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QF = os.path.join(ROOT, "prints", "queue.json")
OUT = os.path.join(ROOT, "site", "prints")
SITE = "https://talon-sensor-shoe.vercel.app/prints/"
REPO = "https://github.com/cassiusp-beep/talon-sensor-shoe"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
q = json.load(open(QF))
TZ = ZoneInfo(q["timezone"])
P = lambda s: dt.datetime.fromisoformat(s) if s else None


def when(arg):
    now = dt.datetime.now(TZ).replace(tzinfo=None, second=0, microsecond=0)
    if not arg: return now
    if "T" in arg: return dt.datetime.fromisoformat(arg)
    h, m = map(int, arg.split(":")); return now.replace(hour=h, minute=m)


args = [a for a in sys.argv[1:] if a != "--push"]
if args and args[0] in ("start", "done"):
    j = next(x for x in q["jobs"] if x["id"] == int(args[1])); t = when(args[2] if len(args) > 2 else None)
    if args[0] == "start":
        j.update(status="printing", started=t.isoformat(timespec="minutes"))
    else:
        j.update(status="done", finished=t.isoformat(timespec="minutes"))
        j["started"] = j["started"] or (t - dt.timedelta(hours=j["hours"])).isoformat(timespec="minutes")
    json.dump(q, open(QF, "w"), indent=1)
    print(f"job {j['id']} -> {j['status']} at {t:%a %H:%M}")

# ---------------- timeline ----------------
chg = dt.timedelta(minutes=q["changeover_min"]); cursor = None; planned = P(q.get("planned_next_start"))
for j in q["jobs"]:
    H, cool = dt.timedelta(hours=j["hours"]), dt.timedelta(minutes=j["cooldown_min"])
    if j["status"] == "done":
        end = P(j["finished"]); start = P(j["started"]) or end - H
    elif j["status"] == "printing":
        start = P(j["started"]); end = start + H
    else:
        start = cursor if cursor else planned
        if planned and start < planned: start = planned
        end = start + H
    rnd = lambda t: (t + dt.timedelta(seconds=30)).replace(second=0, microsecond=0)
    start, end = rnd(start), rnd(end)
    j["_start"], j["_end"], j["_remove"] = start, end, end + cool
    cursor = end + cool + chg
deadline = P(q["deadline"]); last = q["jobs"][-1]["_remove"]
buffer_h = (deadline - last).total_seconds() / 3600
cur = next((j for j in q["jobs"] if j["status"] == "printing"), None)
nxt = next((j for j in q["jobs"] if j["status"] in ("next", "queued")), None)
done_n = sum(j["status"] == "done" for j in q["jobs"]); left_h = sum(j["hours"] for j in q["jobs"] if j["status"] != "done")
f = lambda t: f"{t:%a %b %-d, %-I:%M %p}"

# ---------------- thumbnails ----------------
os.makedirs(os.path.join(OUT, "thumbs"), exist_ok=True)
for j in q["jobs"]:
    with zipfile.ZipFile(os.path.join(ROOT, j["file"])) as z:
        open(os.path.join(OUT, "thumbs", f"job_{j['id']}.png"), "wb").write(z.read("Metadata/plate_1.png"))

# ---------------- JSON + ICS ----------------
pub = {k: v for k, v in q.items() if k != "jobs"}
pub["generated"] = dt.datetime.now(TZ).isoformat(timespec="minutes")
pub["all_done_eta"] = last.isoformat(timespec="minutes"); pub["buffer_hours_before_deadline"] = round(buffer_h, 1)
pub["jobs"] = [{**{k: v for k, v in j.items() if not k.startswith("_")}, "start_eta": j["_start"].isoformat(timespec="minutes"),
                "end_eta": j["_end"].isoformat(timespec="minutes"), "remove_after": j["_remove"].isoformat(timespec="minutes"),
                "download": f"{REPO}/raw/main/{j['file'].replace(' ', '%20')}", "thumbnail": f"{SITE}thumbs/job_{j['id']}.png"} for j in q["jobs"]]
json.dump(pub, open(os.path.join(OUT, "queue.json"), "w"), indent=1)
U = lambda t: t.replace(tzinfo=TZ).astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"); seq = int(dt.datetime.now().timestamp()) // 60
ev = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TALON//print tracker//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:TALON prints"]
for j in q["jobs"]:
    if j["status"] == "done": continue
    d = (f"File: {j['file']}\nDownload: {REPO}/raw/main/{j['file']}\nMaterial: {j['material']}  Filament preset: {j['filament_preset']}  "
         f"Process preset: {j['process_preset']}\nSlicer time: {j['hours']:.2f} h. Let it cool {j['cooldown_min']} min before removing "
         f"(remove after {f(j['_remove'])}).\nTracker: {SITE}")
    ev += ["BEGIN:VEVENT", f"UID:talon-print-{j['id']}@talon-sensor-shoe", f"SEQUENCE:{seq}", f"DTSTAMP:{stamp}",
           f"DTSTART:{U(j['_start'])}", f"DTEND:{U(j['_remove'])}", f"SUMMARY:{esc(f'Print {j[chr(105)+chr(100)]}: ' + j['name'])}",
           f"DESCRIPTION:{esc(d)}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc('Load print ' + str(j['id']))}",
           "TRIGGER:-PT10M", "END:VALARM", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc('Print ' + str(j['id']) + ' cool - remove from plate')}",
           "TRIGGER;RELATED=END:PT0M", "END:VALARM", "END:VEVENT"]
ev += ["BEGIN:VEVENT", "UID:talon-deadline@talon-sensor-shoe", f"SEQUENCE:{seq}", f"DTSTAMP:{stamp}", f"DTSTART:{U(deadline)}",
       f"DTEND:{U(deadline + dt.timedelta(minutes=30))}", "SUMMARY:TALON pair 1 due", "END:VEVENT", "END:VCALENDAR"]
def fold(line):                       # RFC 5545: lines over 75 octets continue on the next line after a space
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > 74: out.append(cur); cur = " " + ch
        else: cur += ch
    return "\r\n".join(out + [cur])
open(os.path.join(OUT, "schedule.ics"), "w").write("\r\n".join(fold(l) for l in ev) + "\r\n")

# ---------------- page ----------------
E = html.escape
DOT = {"done": ("var(--blue)", "Done"), "printing": ("var(--yel)", "Printing"), "next": ("transparent", "Next"), "queued": ("transparent", "Queued")}
cards = []
for j in q["jobs"]:
    col, lab = DOT[j["status"]]
    when_txt = (f"Finished {f(j['_end'])}" if j["status"] == "done" else
                f"Started {f(j['_start'])} · done about {f(j['_end'])}" if j["status"] == "printing" else
                f"Start about {f(j['_start'])} · done about {f(j['_end'])}")
    cards.append(f'''<article class="job s-{j['status']}"><img src="thumbs/job_{j['id']}.png" alt="Bambu Studio preview of print {j['id']}" width="160" height="160">
<div><h2><span class="dot" style="background:{col}"></span><span class="n">{j['id']}</span> {E(j['name'])}</h2>
<p class="st">{lab} · {j['hours']:.2f} h · {E(j['material'])}</p><p>{when_txt}</p>
<p>Remove after <b>{f(j['_remove'])}</b> ({j['cooldown_min']} min cool-down)</p>
<p class="small">File: <code>{E(j['file'])}</code> · <a href="{REPO}/raw/main/{E(j['file'])}">download</a><br>Presets: {E(j['filament_preset'])} + {E(j['process_preset'])}</p></div></article>''')
now_txt = (f"Printing now: <b>{cur['id']}. {E(cur['name'])}</b>, done about {f(cur['_end'])}" if cur else "Nothing printing right now.")
next_txt = f"Next: <b>{nxt['id']}. {E(nxt['name'])}</b>, start about {f(nxt['_start'])}" if nxt else "All prints done."
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TALON Print Tracker</title><link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&display=swap" rel="stylesheet">
<style>
/* VOICE work: a print run sheet pinned next to the printer
   IDEA the job board of a print shop: one row per job, a coloured dot for its state, the time it frees the printer
   PICTURE each job's own Bambu Studio preview, so the file in hand can be matched at a glance
   COLOUR white, near-black ink; blue = done, yellow = printing (Cassius's key); grey ring = waiting
   TYPE Archivo 800 titles, Archivo 400 text
   LAYOUT summary band with now / next / finish vs deadline, then the job list in print order; one column on phones */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#121417);--ink:light-dark(#15171b,#eef0f3);--mute:light-dark(#5d636c,#a7adb6);--rule:light-dark(#dcdfe4,#2d3238);--panel:light-dark(#f4f5f7,#1b1e22);--blue:#2464d6;--yel:#f2b705}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Archivo,"Helvetica Neue",Arial,sans-serif}}
.band{{padding:clamp(20px,4vw,44px) max(5vw,16px)}}.wrap{{max-width:1100px;margin:0 auto}}
h1{{font-weight:800;font-size:clamp(30px,4vw,44px);line-height:1.05;letter-spacing:-.02em;margin:0 0 10px}}
.sum{{display:grid;grid-template-columns:repeat(auto-fit,minmax(14em,1fr));gap:10px 24px;margin:14px 0 6px}}.sum div{{background:var(--panel);border-radius:6px;padding:10px 14px}}
.sum b.big{{display:block;font-size:22px;font-weight:800}}
.job{{display:grid;grid-template-columns:160px minmax(0,1fr);gap:18px;padding:16px 0;border-top:1px solid var(--rule);break-inside:avoid}}
.job img{{width:160px;height:160px;object-fit:contain;background:#fff;border:1px solid var(--rule);border-radius:6px}}
h2{{font-size:20px;margin:0 0 4px;display:flex;align-items:center;gap:8px;font-weight:800}}.n{{color:var(--mute)}}
.dot{{width:14px;height:14px;border-radius:50%;border:2px solid var(--mute);flex:none}}.s-done .dot{{border-color:var(--blue)}}.s-printing .dot{{border-color:var(--yel)}}
.st{{color:var(--mute);margin:0 0 6px}}p{{margin:2px 0}}.small{{font-size:14px;color:var(--mute);margin-top:6px}}
code{{font-size:13px;overflow-wrap:anywhere;background:var(--panel);padding:1px 4px;border-radius:4px}}a{{color:var(--ink)}}
.key span{{display:inline-flex;align-items:center;gap:6px;margin-right:16px}}.key i{{width:12px;height:12px;border-radius:50%;display:inline-block;border:2px solid var(--mute)}}
.links a{{margin-right:16px}}
@media(max-width:560px){{.job{{grid-template-columns:96px minmax(0,1fr)}}.job img{{width:96px;height:96px}}}}
@media print{{.band{{padding:12px 16px}}.links{{display:none}}.job img{{width:120px;height:120px}}.job{{grid-template-columns:120px 1fr;padding:8px 0}}body{{font-size:12px}}h2{{font-size:15px}}}}
</style></head><body><section class="band"><div class="wrap">
<h1>TALON print tracker</h1>
<p>{E(q['project'])} · {E(q['printer'])}. Updated {f(dt.datetime.fromisoformat(pub['generated']).replace(tzinfo=None))}.</p>
<div class="sum"><div>{now_txt}</div><div>{next_txt}</div>
<div><b class="big">{f(last)}</b>all prints off the plate (due {f(deadline)}: {buffer_h:.0f} h spare)</div>
<div><b class="big">{done_n} of {len(q['jobs'])} done</b>{left_h:.1f} h of printing left</div></div>
<p class="key"><span><i style="background:var(--blue);border-color:var(--blue)"></i>done</span><span><i style="background:var(--yel);border-color:var(--yel)"></i>printing</span><span><i></i>waiting</span></p>
<p class="links"><a href="TALON_print_plan.pdf">PDF</a><a href="schedule.ics">Calendar (.ics)</a><a href="queue.json">Data for agents (JSON)</a><a href="../">Wiring guide</a></p>
<p class="small">Timeline: slicer hours + cool-down + {q['changeover_min']} min changeover per job, back to back (nights included). Cool-down: TPU on Textured PEI, wait until the plate is near room temperature (10–15 min) and flex the plate to release; never pull a warm TPU part. PLA: about 10 min. Before job 13, swap the TPU spool for PLA.</p>
{''.join(cards)}
</div></section></body></html>'''
open(os.path.join(OUT, "index.html"), "w").write(page)
r = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={os.path.join(OUT, 'TALON_print_plan.pdf')}",
                    "file://" + os.path.join(OUT, "index.html")], capture_output=True, text=True, timeout=120)
print(f"built site/prints: {len(q['jobs'])} jobs, now={cur['id'] if cur else '-'}, next={nxt['id'] if nxt else '-'} at {f(nxt['_start']) if nxt else '-'}, "
      f"all off the plate {f(last)}, {buffer_h:.1f} h before the deadline; pdf {'ok' if os.path.exists(os.path.join(OUT, 'TALON_print_plan.pdf')) else 'FAILED'}")
if "--push" in sys.argv:
    subprocess.run(["git", "add", "prints", "site/prints"], cwd=ROOT)
    subprocess.run(["git", "-c", "user.name=cassiusp-beep", "-c", "user.email=cassiusp-beep@users.noreply.github.com", "commit", "-q", "-m",
                    "Print tracker update\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"], cwd=ROOT)
    print(subprocess.run(["git", "push", "-q"], cwd=ROOT, capture_output=True, text=True).stderr or "pushed")
