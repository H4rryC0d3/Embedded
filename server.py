"""Local web dashboard for the I2C/UART debugger."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import Flask, Response, jsonify

ROOT = Path(__file__).resolve().parent
I2C_LOG = ROOT / "i2c_debug.log"
UART_LOG = ROOT / "uart_debug.log"
RUNNER = ROOT / "parallel_runner.py"

app = Flask(__name__)
lock = threading.Lock()
run_state = {"running": False, "started": None, "finished": None, "error": None}

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wirecheck - I&#sup2;C + UART</title><style>
:root{color-scheme:dark;--bg:#0b1017;--line:#243341;--muted:#8ca0b3;--text:#e7f0f7;--cyan:#65e0d0;--lime:#b9ed83}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% -10%,#1d3541 0,transparent 43%),var(--bg);color:var(--text);font:15px/1.5 ui-sans-serif,system-ui,Segoe UI,sans-serif}
main{max-width:1160px;margin:auto;padding:38px 24px 48px}.top{display:flex;justify-content:space-between;align-items:center;gap:24px}.brand{display:flex;align-items:center;gap:13px}.mark{display:grid;place-items:center;width:42px;height:42px;border:1px solid #32645f;border-radius:13px;color:var(--cyan);font-weight:800}.eyebrow{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:2px}h1{font-size:23px;margin:1px 0 0}.mode{border:1px solid #315b59;background:#142722;color:var(--cyan);padding:7px 12px;border-radius:99px;font-size:12px;white-space:nowrap}.intro{margin:40px 0 26px}.intro h2{font-size:clamp(25px,4vw,38px);letter-spacing:-1.4px;line-height:1.12;margin:0 0 10px}.intro p{margin:0;color:var(--muted);max-width:620px}.toolbar{display:flex;align-items:center;gap:12px;margin:24px 0}.button{border:0;border-radius:9px;background:var(--lime);color:#101a11;padding:11px 17px;font-weight:750;cursor:pointer}.button:disabled{opacity:.6;cursor:wait}.secondary{background:#17232f;border:1px solid var(--line);color:var(--text)}.status{color:var(--muted);font-size:13px}.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}.card{background:linear-gradient(160deg,#131e29,#101720);border:1px solid var(--line);border-radius:15px;overflow:hidden}.cardhead{padding:17px 19px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}.cardhead h3{font-size:15px;margin:0}.tag{font-size:11px;color:var(--muted);border:1px solid var(--line);padding:3px 8px;border-radius:99px}pre{height:340px;overflow:auto;margin:0;padding:16px 19px;color:#b5c6d3;font:12px/1.75 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.empty{color:#607384}.foot{margin-top:19px;color:#718597;font-size:12px}.dot{color:var(--cyan)}@media(max-width:700px){main{padding:24px 15px}.top{align-items:flex-start}.cards{grid-template-columns:1fr}.card pre{height:260px}.intro{margin-top:33px}}
.state{font-size:11px;color:#a9b9c5;border:1px solid var(--line);padding:3px 9px;border-radius:99px}.state.missing{color:#ff9f9f;border-color:#713b42;background:#2b171c}.state.ok{color:#b9ed83;border-color:#45663a;background:#1a2818}
</style></head><body><main>
<header class="top"><div class="brand"><div class="mark">I2</div><div><div class="eyebrow">Bench tools / 01</div><h1>Wirecheck</h1></div></div><div class="mode" id="mode">HARDWARE CHECKS</div></header>
<section class="intro"><h2>Protocol checks,<br>without the guesswork.</h2><p id="description">Checks use real hardware. If the Raspberry Pi, I2C device, or UART port is missing, the result reports that it is not connected.</p></section>
<div class="toolbar"><button class="button" id="run" onclick="runTests()">Run checks</button><button class="button secondary" onclick="clearView()">Clear view</button><span class="status" id="status">Ready when you are</span></div>
<section class="cards"><article class="card"><div class="cardhead"><h3><span class="dot">&#9679;</span> &nbsp;I2C bus</h3><span class="state" id="i2c-state">NOT CHECKED</span></div><pre id="i2c"><span class="empty">Click Run checks to check the Raspberry Pi and I2C device.</span></pre></article><article class="card"><div class="cardhead"><h3><span class="dot">&#9679;</span> &nbsp;UART link</h3><span class="state" id="uart-state">NOT CHECKED</span></div><pre id="uart"><span class="empty">Click Run checks to check the configured serial port.</span></pre></article></section>
<div class="foot">Local dashboard - <span id="clock"></span></div></main><script>
const fields={i2c:'i2c_debug.log',uart:'uart_debug.log'};let sources={};
function setDeviceState(id,label,kind){const e=document.getElementById(id+'-state');e.textContent=label;e.className='state '+kind}
function connect(){for(const [id,file] of Object.entries(fields)){if(sources[id])sources[id].close();let el=document.getElementById(id);el.textContent='';setDeviceState(id,'CHECKING','');const s=new EventSource('/stream/'+file);sources[id]=s;s.onmessage=e=>{el.textContent+=e.data+'\n';el.scrollTop=el.scrollHeight;const line=e.data.toUpperCase();if(line.includes('NOT CONNECTED')||line.includes('UNAVAILABLE')||line.includes('WAS NOT FOUND'))setDeviceState(id,'NOT CONNECTED','missing');else if(line.includes('PASS'))setDeviceState(id,'DEVICE RESPONDING','ok');else if(line.includes('FAIL')||line.includes('ERROR'))setDeviceState(id,'CHECK FAILED','missing')};s.onerror=()=>{}}}
async function runTests(){const b=document.getElementById('run'),st=document.getElementById('status');b.disabled=true;st.textContent='Starting checks...';connect();try{const r=await fetch('/api/run-tests',{method:'POST'}),d=await r.json();st.textContent=d.message||'Checks started';}catch(e){st.textContent='Could not start checks';b.disabled=false}}
function clearView(){for(const id of Object.keys(fields))document.getElementById(id).textContent='';document.getElementById('status').textContent='View cleared'}
async function poll(){try{const d=await(await fetch('/api/status')).json();const timedOut=(d.error||'').toUpperCase().includes('TIMED OUT');document.getElementById('status').textContent=d.running?'Checks running...':(timedOut?'No device response after 90 seconds. Check Pi, I2C, and UART connections.':(d.error?'A device is not connected or a hardware check failed. See the panels.':(d.finished?'Last run finished':'Ready when you are')));if(!d.running&&d.error){for(const id of Object.keys(fields)){if(document.getElementById(id+'-state').textContent==='CHECKING')setDeviceState(id,timedOut?'NO RESPONSE - NOT CONNECTED':'CHECK FAILED','missing')}}document.getElementById('run').disabled=d.running}catch(e){}}
setInterval(()=>document.getElementById('clock').textContent=new Date().toLocaleTimeString(),1000);setInterval(poll,1000);poll();
</script></body></html>'''


def stream_file(path: Path):
    def generate():
        position = path.stat().st_size if path.exists() else 0
        while True:
            try:
                with path.open("r", encoding="utf-8", errors="replace") as stream:
                    stream.seek(position)
                    line = stream.readline()
                    if line:
                        position = stream.tell()
                        yield f"data: {line.rstrip()}\n\n"
                    else:
                        time.sleep(0.2)
            except FileNotFoundError:
                time.sleep(0.2)
    return generate


def start_runner():
    with lock:
        if run_state["running"]:
            return
        run_state.update(running=True, started=time.time(), finished=None, error=None)
    env = os.environ.copy()
    env.pop("I2C_UART_SIMULATION", None)
    try:
        result = subprocess.run([sys.executable, str(RUNNER)], cwd=ROOT, env=env, capture_output=True, text=True)
        with lock:
            if result.returncode:
                run_state["error"] = (result.stderr or result.stdout or f"Runner exited with code {result.returncode}")[-1200:]
    except Exception as exc:
        with lock:
            run_state["error"] = str(exc)
    finally:
        with lock:
            run_state.update(running=False, finished=time.time())


@app.get("/")
def home():
    return PAGE


@app.post("/api/run-tests")
def run_tests():
    with lock:
        if run_state["running"]:
            return jsonify(message="Checks are already running", running=True), 409
    threading.Thread(target=start_runner, daemon=True).start()
    return jsonify(message="Hardware checks started; missing devices will be reported")


@app.get("/stream/<logfile>")
def stream(logfile):
    files = {I2C_LOG.name: I2C_LOG, UART_LOG.name: UART_LOG}
    path = files.get(logfile)
    if path is None:
        return "Invalid log", 404
    return Response(stream_file(path)(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/status")
def status():
    with lock:
        return jsonify(**run_state)


if __name__ == "__main__":
    print("Dashboard: http://127.0.0.1:8010")
    print("Mode: hardware checks; missing hardware will be reported as not connected")
    app.run(host="127.0.0.1", port=8010, threaded=True)
