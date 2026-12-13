#!/usr/bin/env python3
"""Tiny PM tool for Infra-OS. Stdlib only. Data: pm/board.json.

CLI (for Claude / agents, token-cheap):
  pm.py brief                      # session start: last checkpoint + what changed since + active work
  pm.py ls [-p P1] [-s doing] [-o me]
  pm.py show ID
  pm.py add "title" [-p P0] [-o claude] [-s backlog] [-n "notes"]
  pm.py mv ID STATUS               # backlog|todo|doing|blocked|done
  pm.py set ID field=value ...     # title/phase/owner/notes
  pm.py note ID "text"             # append to notes
  pm.py log "text" [-w me]         # free log line (manual work, decisions)
  pm.py checkpoint "summary" --next "next step" [--vm SNAPSHOT]
  pm.py serve [--port 8765]        # web board on http://127.0.0.1:8765
"""
import argparse, json, os, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB = os.path.join(HERE, "board.json")
STATUSES = ["backlog", "todo", "doing", "blocked", "done"]
OWNERS = ["me", "claude", "agent"]


def now():
    return time.strftime("%Y-%m-%d %H:%M")


def load():
    if not os.path.exists(DB):
        return {"next_id": 1, "items": [], "log": []}
    with open(DB) as f:
        return json.load(f)


def save(d):
    tmp = DB + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, DB)


def find(d, iid):
    for it in d["items"]:
        if it["id"] == int(iid):
            return it
    sys.exit(f"no item {iid}")


def git(*a):
    try:
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def add_log(d, text, who="claude", kind="log", **extra):
    d["log"].append({"ts": now(), "who": who, "kind": kind, "text": text, **extra})


def fmt(it):
    return f"#{it['id']:<3} [{it['status']:<7}] {it['phase']:<3} @{it['owner']:<6} {it['title']}"


# ---------------- CLI ----------------
def cmd_brief(d, a):
    cps = [l for l in d["log"] if l["kind"] == "checkpoint"]
    last = cps[-1] if cps else None
    if last:
        print(f"LAST CHECKPOINT {last['ts']} ({last['who']}): {last['text']}")
        print(f"  NEXT: {last.get('next', '-')}")
        if last.get("vm"):
            print(f"  VM snapshot: {last['vm']}")
        since = last["ts"]
        newer = [l for l in d["log"] if l["ts"] >= since and l is not last]
        if newer:
            print("LOG SINCE CHECKPOINT:")
            for l in newer[-15:]:
                print(f"  {l['ts']} @{l['who']}: {l['text']}")
        changed = [it for it in d["items"] if it.get("updated", "") > since]
        if changed:
            print("ITEMS CHANGED SINCE CHECKPOINT:")
            for it in changed:
                print("  " + fmt(it))
        if last.get("git"):
            ex = ["--", ".", ":!pm/board.json"]  # board changes are already shown above
            diff = git("diff", "--stat", last["git"], *ex)
            committed = git("log", "--oneline", f"{last['git']}..HEAD", *ex)
            if committed:
                print("COMMITS SINCE:\n  " + committed.replace("\n", "\n  "))
            if diff:
                print("FILES CHANGED SINCE (git diff --stat):\n  " + diff.replace("\n", "\n  "))
    else:
        print("No checkpoint yet.")
    unt = git("status", "--short", "--", ".", ":!pm/board.json")
    if unt:
        print("UNCOMMITTED:\n  " + unt.replace("\n", "\n  "))
    act = [it for it in d["items"] if it["status"] in ("doing", "blocked")]
    nxt = [it for it in d["items"] if it["status"] == "todo"][:8]
    print("ACTIVE:" if act else "ACTIVE: none")
    for it in act:
        print("  " + fmt(it))
    print("TODO (top):" if nxt else "TODO: none")
    for it in nxt:
        print("  " + fmt(it))
    counts = {s: sum(1 for i in d["items"] if i["status"] == s) for s in STATUSES}
    print("COUNTS: " + " ".join(f"{k}={v}" for k, v in counts.items()))


def cmd_ls(d, a):
    for it in d["items"]:
        if a.p and it["phase"] != a.p: continue
        if a.s and it["status"] != a.s: continue
        if a.o and it["owner"] != a.o: continue
        print(fmt(it))


def cmd_show(d, a):
    it = find(d, a.id)
    print(fmt(it))
    print(f"updated {it.get('updated')}")
    if it.get("notes"):
        print(it["notes"])


def cmd_add(d, a):
    it = {"id": d["next_id"], "title": a.title, "phase": a.p, "owner": a.o, "status": a.s,
          "notes": a.n or "", "updated": now()}
    d["next_id"] += 1
    d["items"].append(it)
    save(d)
    print(fmt(it))


def cmd_mv(d, a):
    if a.status not in STATUSES: sys.exit(f"status must be one of {STATUSES}")
    it = find(d, a.id)
    it["status"], it["updated"] = a.status, now()
    save(d)
    print(fmt(it))


def cmd_set(d, a):
    it = find(d, a.id)
    for kv in a.kv:
        k, _, v = kv.partition("=")
        if k not in ("title", "phase", "owner", "notes", "status"): sys.exit(f"bad field {k}")
        it[k] = v
    it["updated"] = now()
    save(d)
    print(fmt(it))


def cmd_note(d, a):
    it = find(d, a.id)
    it["notes"] = (it.get("notes", "") + f"\n[{now()}] {a.text}").strip()
    it["updated"] = now()
    save(d)
    print(fmt(it))


def cmd_log(d, a):
    add_log(d, a.text, a.w)
    save(d)
    print("logged")


def cmd_checkpoint(d, a):
    add_log(d, a.summary, a.w, "checkpoint", next=a.next or "", git=git("rev-parse", "HEAD"), vm=a.vm or "")
    save(d)
    print("checkpoint saved")


# ---------------- Web ----------------
PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Infra-OS PM</title>
<style>
body{font:14px system-ui,sans-serif;margin:0;background:#f4f4f2;color:#222}
header{display:flex;gap:10px;align-items:center;padding:10px 16px;background:#1f2a30;color:#fff}
header b{margin-right:auto}select,input,textarea,button{font:inherit}
.cols{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;padding:12px}
.col{background:#e7e7e3;border-radius:8px;padding:8px;min-height:200px}
.col h3{margin:0 0 8px;font-size:12px;text-transform:uppercase;color:#555}
.card{background:#fff;border-radius:6px;padding:7px 8px;margin-bottom:6px;cursor:pointer;box-shadow:0 1px 1px #0002}
.card small{color:#777}.me{border-left:3px solid #c77d1a}.claude{border-left:3px solid #4b6fd6}.agent{border-left:3px solid #2e9e6b}
.side{padding:0 12px 12px;display:grid;grid-template-columns:1fr 1fr;gap:12px}
.box{background:#fff;border-radius:8px;padding:10px}.box h3{margin:0 0 6px;font-size:13px}
.log div{border-bottom:1px solid #eee;padding:3px 0;font-size:13px}.cp{background:#fff6dd}
dialog{border:0;border-radius:8px;width:440px}dialog label{display:block;margin-top:6px;font-size:12px;color:#555}
dialog input,dialog select,dialog textarea{width:100%;box-sizing:border-box}textarea{height:120px}
</style></head><body>
<header><b>Infra-OS PM</b>
<select id="fp"><option value="">All phases</option></select>
<select id="fo"><option value="">All owners</option><option>me</option><option>claude</option><option>agent</option></select>
<button onclick="edit()">+ Item</button></header>
<div class="cols" id="cols"></div>
<div class="side">
 <div class="box"><h3>Log / checkpoints</h3>
  <form onsubmit="return addLog(event)"><input id="lt" placeholder="What did you do by hand? (logged as @me)" style="width:80%"> <button>Log</button></form>
  <div class="log" id="log"></div></div>
 <div class="box"><h3>Legend</h3><p>Left bar: <span style="color:#c77d1a">me</span> · <span style="color:#4b6fd6">claude</span> · <span style="color:#2e9e6b">agent</span>.<br>
 Click a card to edit. Log your manual work so the next Claude session sees it (<code>pm.py brief</code>).</p></div>
</div>
<dialog id="dlg"><form method="dialog" onsubmit="saveItem()">
<input type="hidden" id="eid"><label>Title</label><input id="et" required>
<label>Phase</label><input id="ep" placeholder="P0"><label>Owner</label><select id="eo"><option>me</option><option>claude</option><option>agent</option></select>
<label>Status</label><select id="es"></select><label>Notes</label><textarea id="en"></textarea>
<p><button>Save</button> <button type="button" onclick="dlg.close()">Cancel</button></p></form></dialog>
<script>
const S=["backlog","todo","doing","blocked","done"];let B;
es.innerHTML=S.map(s=>`<option>${s}</option>`).join("");
const esc=s=>(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function load(){B=await (await fetch("api/board")).json();
 const ph=[...new Set(B.items.map(i=>i.phase))].sort(),cur=fp.value;
 fp.innerHTML='<option value="">All phases</option>'+ph.map(p=>`<option ${p==cur?"selected":""}>${p}</option>`).join("");render();}
function render(){cols.innerHTML=S.map(s=>`<div class="col" ondragover="event.preventDefault()" ondrop="drop(event,'${s}')"><h3>${s} (${B.items.filter(i=>i.status==s&&ok(i)).length})</h3>`+
 B.items.filter(i=>i.status==s&&ok(i)).map(i=>`<div class="card ${i.owner}" draggable="true" ondragstart="event.dataTransfer.setData('id',${i.id})" onclick="edit(${i.id})">${esc(i.title)}<br><small>#${i.id} · ${i.phase} · @${i.owner}</small></div>`).join("")+"</div>").join("");
 log.innerHTML=B.log.slice(-40).reverse().map(l=>`<div class="${l.kind=='checkpoint'?'cp':''}"><small>${l.ts} @${l.who}</small> ${l.kind=='checkpoint'?'<b>CHECKPOINT</b> ':''}${esc(l.text)}${l.next?' → <i>next: '+esc(l.next)+'</i>':''}</div>`).join("");}
const ok=i=>(!fp.value||i.phase==fp.value)&&(!fo.value||i.owner==fo.value);fp.onchange=fo.onchange=render;
async function post(u,b){await fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});load();}
function drop(e,s){post("api/item",{id:+e.dataTransfer.getData("id"),status:s});}
function edit(id){const i=B.items.find(x=>x.id==id)||{phase:fp.value||"P0",owner:"me",status:"backlog"};
 eid.value=i.id||"";et.value=i.title||"";ep.value=i.phase;eo.value=i.owner;es.value=i.status;en.value=i.notes||"";dlg.showModal();}
function saveItem(){post("api/item",{id:eid.value?+eid.value:null,title:et.value,phase:ep.value,owner:eo.value,status:es.value,notes:en.value});}
function addLog(e){e.preventDefault();if(lt.value)post("api/log",{text:lt.value});lt.value="";return false;}
load();setInterval(load,10000);
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json"):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.send(200, PAGE, "text/html; charset=utf-8")
        if self.path == "/api/board":
            return self.send(200, json.dumps(load()))
        self.send(404, "{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        d = load()
        if self.path == "/api/item":
            if body.get("id"):
                it = find(d, body["id"])
            else:
                it = {"id": d["next_id"], "title": "", "phase": "P0", "owner": "me", "status": "backlog", "notes": ""}
                d["next_id"] += 1
                d["items"].append(it)
            for k in ("title", "phase", "owner", "status", "notes"):
                if k in body and body[k] is not None:
                    it[k] = body[k]
            it["updated"] = now()
        elif self.path == "/api/log":
            add_log(d, body.get("text", ""), "me")
        else:
            return self.send(404, "{}")
        save(d)
        self.send(200, '{"ok":true}')


def cmd_serve(d, a):
    print(f"PM board: http://127.0.0.1:{a.port}")
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


def main():
    p = argparse.ArgumentParser(description="Infra-OS mini PM")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("brief")
    x = sp.add_parser("ls"); x.add_argument("-p"); x.add_argument("-s"); x.add_argument("-o")
    x = sp.add_parser("show"); x.add_argument("id")
    x = sp.add_parser("add"); x.add_argument("title"); x.add_argument("-p", default="P0")
    x.add_argument("-o", default="claude", choices=OWNERS); x.add_argument("-s", default="backlog", choices=STATUSES); x.add_argument("-n")
    x = sp.add_parser("mv"); x.add_argument("id"); x.add_argument("status")
    x = sp.add_parser("set"); x.add_argument("id"); x.add_argument("kv", nargs="+")
    x = sp.add_parser("note"); x.add_argument("id"); x.add_argument("text")
    x = sp.add_parser("log"); x.add_argument("text"); x.add_argument("-w", default="claude", choices=OWNERS)
    x = sp.add_parser("checkpoint"); x.add_argument("summary"); x.add_argument("--next"); x.add_argument("--vm")
    x.add_argument("-w", default="claude", choices=OWNERS)
    x = sp.add_parser("serve"); x.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    globals()["cmd_" + a.cmd](load(), a)


if __name__ == "__main__":
    main()
