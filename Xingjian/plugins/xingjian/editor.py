"""Short-lived loopback editor. No requests to external services."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import datetime as dt
import hmac
import json
import secrets
import time
import webbrowser
from memory import template_html, encode

def make_server(vault):
    key=secrets.token_urlsafe(32)
    class Editor(BaseHTTPRequestHandler):
        def log_message(self,*args): pass

        def send(self,status,payload=b'',mime='application/json; charset=utf-8'):
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(payload)))
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.headers.get('Host')!=host or self.path!='/':
                return self.send(404)
            template=template_html()
            page=template.replace('<!--XJ_DATA-->',encode(dict(live=True,cards=[])))
            self.send(200,page.encode(),'text/html; charset=utf-8')

        def do_POST(self):
            if (self.headers.get('Host')!=host or self.path!='/api' or self.headers.get('Origin')!=origin
                    or self.headers.get_content_type()!='application/json'
                    or not hmac.compare_digest(self.headers.get('X-Xingjian','').encode(),key.encode())):
                return self.send(403)
            try:
                size=int(self.headers.get('Content-Length','-1'))
                if size<0 or size>150_000: return self.send(413)
                msg=json.loads(self.rfile.read(size).decode())
                action=msg['action']
                params=msg.get('params',{})
                server.last=time.monotonic()
                if action=='list':
                    with vault.connect() as db:
                        result={'cards':vault.cards(db,True),'generated':dt.datetime.now().isoformat(timespec='seconds')}
                elif action in ('read','save','archive','restore','backup'):
                    result=getattr(vault,action)(**params)
                elif action=='close':
                    result={'closed':True}
                    server.closed_by_user=True
                else:
                    return self.send(400)
                self.send(200,encode(result).encode())
            except (ValueError,TypeError,KeyError) as e:
                self.send(400,encode({'error':str(e) if isinstance(e,ValueError) else '参数有误'}).encode())
            except Exception:
                self.send(500,encode({'error':'无法访问本地资料库，请检查文件权限或重试'}).encode())

    server=ThreadingHTTPServer(('127.0.0.1',0),Editor)
    host='127.0.0.1:'+str(server.server_port)
    origin='http://'+host
    server.timeout=0.5
    server.last=time.monotonic()
    server.closed_by_user=False
    server.url=origin+'/#'+key
    return server

def launch(vault,no_open=False):
    with make_server(vault) as server:
        print('本机编辑器 · 闲置 30 分钟自动退出。请勿分享临时链接。',flush=True)
        if no_open or not webbrowser.open(server.url):
            print(server.url,flush=True)
        try:
            while not server.closed_by_user and time.monotonic()-server.last<1800:
                server.handle_request()
        except KeyboardInterrupt:
            pass
