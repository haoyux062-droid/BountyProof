import argparse,json,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from proof import audit,fetch,samples

from collections import deque
recent=deque()
budget_lock=threading.Lock()

def permit(now):
    with budget_lock:
        while recent and recent[0]<=now-60:
            recent.popleft()
        if len(recent)>=60:
            return False
        recent.append(now)
        return True

gate=threading.Lock()
cached=None
last_attempt=-10000
target='https://github.com/python/cpython/issues/100000'

def review_issue(text,sprite):
    global cached,last_attempt
    if sprite and text!=target:
        raise ValueError
    with gate:
        if sprite:
            age=time.monotonic()-last_attempt
            if cached and age<900:
                return dict(cached,cache='Replay · 15 min cache')
            if age<60:
                raise ValueError
            cached=None
            last_attempt=time.monotonic()
        body,state=fetch(text,sprite)
        result=audit(body,('Sprites custom API · ' if sprite else 'Public GET · ')+text,state)
        result['trace']=dict(transport='Sprites custom API' if sprite else 'Direct public GitHub',
            method='GET',status=200,resource=text,identity_checked=True,issue_state=state)
        if sprite:
            # Never return external issue text or third-party identities to demo viewers.
            result['evidence']={k:[] for k in result['evidence']}
            result['evidence']['Issue status']=[dict(line='API',quote='state = '+state)]
            cached=result
        return result

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self,*args):
        pass
    def respond(self,data,status=200,mime='application/json'):
        if not isinstance(data,bytes):
            data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path=='/config':
            return self.respond(dict(samples=samples,sprite=self.server.sprite))
        if self.path in ('/','/app.js'):
            file,mime=('index.html','text/html') if self.path=='/' else ('app.js','text/javascript')
            return self.respond(Path(__file__).with_name(file).read_bytes(),200,mime)
        self.respond({},404)
    def do_POST(self):
        if self.server.sprite and not permit(time.monotonic()):
            return self.respond({'error':'Demo busy. Try again in one minute.'},429)
        try:
            if self.path!='/audit' or self.headers.get('Content-Type')!='application/json':
                raise ValueError
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=100000:
                raise ValueError
            if self.server.sprite and (size>4096 or self.headers.get('Transfer-Encoding')):
                raise ValueError
            req=json.loads(self.rfile.read(size))
            text=req['input'].strip()
            if req['kind']=='issue':
                result=review_issue(text,self.server.sprite)
            elif req['kind']=='text':
                if self.server.sprite and text not in samples.values():
                    raise ValueError
                result=audit(text)
            else:
                raise ValueError
        except Exception:
            return self.respond({'error':'Check public issue URL, gateway availability or input size. No fallback used.'},400)
        self.respond(result)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--sprite',action='store_true')
    cli.add_argument('--port',type=int,default=8080)
    args=cli.parse_args()
    http=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    http.sprite=args.sprite
    print('http://127.0.0.1:'+str(args.port),flush=True)
    http.serve_forever()
