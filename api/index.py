import os, sys, json
from http.server import BaseHTTPRequestHandler
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import demo

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>promptlog-eval</title>
<style>body{font:16px/1.5 system-ui;max-width:760px;margin:30px auto;padding:0 16px}code,pre{background:#f1f1f1;padding:2px 5px}td,th{border-bottom:1px solid #ccc;padding:6px;text-align:left}</style>
<h1>promptlog-eval</h1><p>Guard checks, latency and failure stats, and a prompt change log for LLM calls. Demo data comes from a <b>scripted fake model</b>, not a real one.</p>
<table id=t><tr><th>version<th>prompt<th>passed<th>call failures<th>median s<th>change</tr></table>
<script>fetch('/api/runs').then(r=>r.json()).then(d=>{for(const e of d){const s=e.summary;document.getElementById('t').insertAdjacentHTML('beforeend','<tr><td>'+e.version+'<td>'+e.prompt.replace(/</g,'&lt;')+'<td>'+s.passed+'/'+s.cases+'<td>'+s.call_failures+'<td>'+s.median_latency+'<td>'+(e.passed_delta===null?'-':(e.passed_delta>0?'+':'')+e.passed_delta)+'</tr>')}})</script>"""


class handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        b = body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/api/runs":
            return self._send(200, json.dumps(demo.build()), "application/json")
        if self.path == "/health":
            return self._send(200, '{"status":"ok","synthetic":true}', "application/json")
        if self.path == "/":
            return self._send(200, PAGE, "text/html; charset=utf-8")
        return self._send(404, '{"error":"Not found"}', "application/json")
