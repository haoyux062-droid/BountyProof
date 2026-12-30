"""Local server exercise. Optional --live uses one anonymous public GET."""
import json, threading, sys
from urllib.request import urlopen, Request
from server import Handler,ThreadingHTTPServer
http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
http.sprite=False
threading.Thread(target=http.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(http.server_port)
def review(kind,value):
    req=Request(base+'/audit',json.dumps(dict(kind=kind,input=value)).encode(),{'Content-Type':'application/json'})
    return json.load(urlopen(req))
try:
    assert b'BountyProof' in urlopen(base).read()
    assert b'textContent' in urlopen(base+'/app.js').read()
    for key,text in json.load(urlopen(base+'/config'))['samples'].items():
        r=review('text',text)
        print(key,r['verdict'])
        if key.startswith('Perfect'):
            with open('example.json','w') as f:
                json.dump(r,f,indent=2)
    if '--live' in sys.argv:
        r=review('issue','https://github.com/python/cpython/issues/100000')
        print(r['source'],r['state'],r['verdict'],r['checked'],r['sha256'])
finally:
    http.shutdown()
    http.server_close()
