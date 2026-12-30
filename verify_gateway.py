"""Run on the Sprite against the installed service. Emits only an allowlist."""
from urllib.request import Request,build_opener,ProxyHandler
import json
from proof import NoRedirect

def verify():
    client=build_opener(ProxyHandler({}),NoRedirect())
    base='http://127.0.0.1:8080'
    url='https://github.com/python/cpython/issues/100000'
    if json.load(client.open(base+'/config',timeout=3))['sprite'] is not True:
        raise ValueError
    req=Request(base+'/audit',data=json.dumps(dict(kind='issue',input=url)).encode(),
                headers={'Content-Type':'application/json'})
    r=json.load(client.open(req,timeout=25))
    trace=r['trace']
    if trace!=dict(transport='Sprites custom API',method='GET',status=200,
                   identity_checked=True,issue_state=r['state'],resource=url):
        raise ValueError
    print(json.dumps({k:r[k] for k in ('mode','trace','checked','sha256','verdict','state','source','blockers','questions','steps','brief','checks','evidence','pool','award_candidates','income','conditional_gross','deadline_utc','cache') if k in r},indent=2))

if __name__=='__main__':
    try:
        verify()
    except Exception:
        raise SystemExit('Verification unavailable. No direct fallback or retry.')
