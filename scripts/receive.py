"""Short-lived local form for browser-selected, user-authorized ChatGPT text."""
import argparse, json, os, secrets, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

def receive(target, minutes):
    route = '/' + secrets.token_urlsafe(24)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def check(self):
            return self.path == route and self.headers.get('Host') == host
        def respond(self, label):
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','same-origin')
            self.send_header('Content-Security-Policy',"default-src 'none'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(('<!doctype html><meta charset=utf-8><title>AI Wrapped · 本机导入</title><h1>仅保存到本机</h1><p>'+label+'</p><form method=post autocomplete=off><label>会话与记忆 JSON<textarea name=data rows=12 cols=64 required></textarea></label><button>保存到本机</button></form>').encode())
        def do_GET(self):
            if not self.check(): return self.send_error(404)
            self.respond('等待导入')
        def do_POST(self):
            if not self.check() or self.headers.get('Origin')!='http://'+host: return self.send_error(403)
            n=int(self.headers.get('Content-Length') or '0')
            if not 0<n<=32000000: return self.send_error(413)
            try:
                data=json.loads(parse_qs(self.rfile.read(n).decode())['data'][0])
                if not isinstance(data,dict) or not all(isinstance(data.get(k,[]),list) for k in ('chats','memories')): raise ValueError()
            except (ValueError, KeyError): return self.send_error(400)
            path=target/('browser-'+secrets.token_hex(6)+'.json')
            with path.open('x',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False)
            self.respond('本机已保存 %d 个对话，%d 条记忆。'%(len(data.get('chats',[])),len(data.get('memories',[]))))
    os.umask(0o077)
    target.mkdir(parents=True,exist_ok=True)
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        host='127.0.0.1:%s'%server.server_port
        print('http://'+host+route, flush=True)
        server.timeout=1
        until=time.monotonic()+60*minutes
        while time.monotonic()<until: server.handle_request()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--minutes',type=int,default=15)
    a=p.parse_args()
    receive(a.directory,a.minutes)
