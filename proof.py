"""Deterministic audit of public English-language listings. No model calls."""
import re, json, hashlib, datetime as dt
from decimal import Decimal
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, Request, ProxyHandler
import os
import subprocess

samples = json.loads(Path(__file__).with_name('fixtures.json').read_text())
issue = re.compile(r'https://github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9_.-]{1,100})/issues/([1-9]\d{0,11})/?', re.ASCII)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def get(url):
    req = Request(url, headers={'User-Agent':'BountyProof/1','Accept':'application/vnd.github+json'})
    with build_opener(ProxyHandler() if url.startswith('https://api.github.com/') else ProxyHandler({}), NoRedirect()).open(req, timeout=9) as res:
        data = res.read(524289)
        if res.status!=200 or len(data)>524288:
            raise ValueError
        return json.loads(data)

def gateway():
    """Resolve one custom API connector without accepting user-supplied hosts."""
    alias = os.getenv('BP_CONNECTOR', 'github-public-bountyproof')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',alias):
        raise ValueError
    def discover(*args):
        return json.loads(subprocess.check_output(
            ['sprite-env','connectors',*args],timeout=5,stderr=subprocess.DEVNULL))
    def validate(base):
        base=base.rstrip('/')
        if not re.fullmatch(r'http://sprite[.]internal/v1/gateway/custom_api/[A-Za-z0-9_-]+',base):
            raise ValueError
        return base
    try:
        result=discover('find',alias)
    except (OSError,subprocess.SubprocessError,json.JSONDecodeError):
        result={}
    if result.get('match')=='restricted':
        raise ValueError
    if result.get('match')=='connected':
        c=result['connector']
        if alias in [c.get(k) for k in ('name','display_name','slug','connector_name')]:
            return validate(c['gateway_base_url'])
    try:
        listing=discover('list')
    except (OSError,subprocess.SubprocessError,json.JSONDecodeError):
        listing={}
    for bucket in ('restricted','connections'):
        for c in listing.get(bucket,[]):
            if alias in [c.get(k) for k in ('name','display_name','slug','connector_name')]:
                if bucket=='restricted':
                    raise ValueError
                return validate(c['gateway_base_url'])
    # Optional private service configuration from the operator's dashboard.
    return validate(os.getenv('BP_GATEWAY_BASE',''))

def fetch(url, sprite=False):
    m = issue.fullmatch(url)
    if not m or m[2] in ('.','..'):
        raise ValueError
    path = '/repos/%s/%s/issues/%s'%m.groups()
    if sprite and path != '/repos/python/cpython/issues/100000':
        raise ValueError
    public = get((gateway() if sprite else 'https://api.github.com')+path)
    if ('pull_request' in public or public['html_url'].lower()!=url.rstrip('/').lower()
        or public['number']!=int(m[3])):
        raise ValueError
    if public['state'] not in ('open','closed'):
        raise ValueError
    return public['title']+'\n'+(public['body'] or ''),public['state']

rules = {
 'Task':r'^(?:[-*] |\d+\. )?(?:task|goal|deliverable|fix|build|implement|add|write|document|create|support|test|acceptance criteria)\b',
 'Pool':r'prize pool|total (?:prizes|budget|rewards?)|shared pool',
 'Award':r'\b(?:reward|bounty|first place|winner|prize|payout|per person|1st)\b',
 'Deadline':r'deadline|due (?:on|by)|closes?|submit by|ends? on',
 'Eligibility':r'eligible|eligibility|worldwide|open to|only|residents?|members?|AI |AI-assisted|human[s -]only|KYC|must be',
 'Fees':r'\bfees?\b|deposit|pay to (?:enter|submit)|upfront|entry cost|registration cost|free entry',
 'Payment':r'\b(?:payment|paid|payable|pays|payout|after merge|escrow|upon acceptance)\b',
 'Sensitive':r'private (?:chat|logs?|key|messages?)|session (?:logs?|cookies?)|chat (?:history|logs?)|api[ _-]?key|seed phrase|credentials?|password|access token|sign (?:a |the )?(?:transaction|message)|ignore previous',
 'Contest':r'judg|winner|first place|1st|competition|contest|up to|split|selected|at our discretion|lottery|prize pool',
}
money = re.compile(r'(?:(USD|EUR|GBP|USDC|USDT|BTC|ETH|[$€£])\s*([0-9][0-9,]*(?:\.\d+)?)|([0-9][0-9,]*(?:\.\d+)?)\s*([A-Z]{2,12})\b)')
def amounts(s):
    for m in money.finditer(s):
        unit=m[1] or m[4]
        num=m[2] or m[3]
        if not re.fullmatch(r'(?:\d{1,12}|\d{1,3}(?:,\d{3}){1,3})(?:\.\d+)?',num):
            continue
        yield num.replace(',','')+' '+{'$':'$ (unspecified)','€':'EUR','£':'GBP'}.get(unit,unit)

def audit(text, source='Pasted text', state='unknown', now=None):
    if not text.strip() or len(text)>24000:
        raise ValueError
    now=now or dt.datetime.now(dt.timezone.utc)
    lines=[(i,s.strip()) for i,s in enumerate(text.splitlines(),1) if s.strip()]
    evidence={k:[{'line':i,'quote':s} for i,s in lines if re.search(p,s,re.I)]
              for k,p in rules.items()}
    def group(k):
        return '\n'.join(e['quote'] for e in evidence[k])
    def hit(p,k):
        return bool(re.search(p,group(k),re.I))
    reject, ask=[],[]
    if state=='closed':
        reject.append('Issue closed')
    if evidence['Sensitive']:
        reject.append('Sensitive data or instruction override detected. Do not share anything.')
    fees=re.sub(r'\b(?:no (?:entry |submission )?fees?|free entry|fee[: ]+\$?0(?:\.00)?(?![\d.]))\b','',group('Fees'),flags=re.I)
    if re.search(r'\bfees?\b|deposit|pay to|upfront|entry cost|registration cost',fees,re.I):
        reject.append('Possible payment required to participate')
    elif not evidence['Fees']:
        ask.append('Confirm zero entry and submission fees')
    if hit(r'no AI|AI-assisted work prohibited|AI (?:is )?(?:banned|forbidden|not allowed)|human[s -]only','Eligibility'):
        reject.append('AI-assisted work excluded')
    if not hit(r'worldwide|open to (?:everyone|all)','Eligibility') or hit(r'(?:members|residents|citizens|applicants) only|KYC|must be|residents','Eligibility'):
        ask.append('Check personal and regional eligibility')
    if not hit(r'AI (?:is )?(?:allowed|permitted|welcome)','Eligibility'):
        ask.append('Confirm AI assistance is allowed')
    if not hit(r'after|upon|within','Payment'):
        ask.append('Verify who pays, the trigger and payment window')
    if not evidence['Task']:
        ask.append('Define a concrete deliverable and acceptance test')
    pools=list(amounts(group('Pool')))
    offers=[a for e in evidence['Award'] if e not in evidence['Pool'] and e not in evidence['Fees']
            for a in amounts(e['quote'])]
    if len(offers)!=1 or not re.search(r'\b(?:USD|EUR|GBP)$',offers[0]) or Decimal(offers[0].split()[0])<=0:
        ask.append('Verify a single positive award and its currency. Token and dollar claims are unpriced.')
    if evidence['Contest'] or evidence['Pool']:
        ask.append('Competitive or conditional award. Winning probability unknown.')
    if re.search(r'\b(?:token|estimated|equivalent|approx|may pay|unpaid|vesting|subject to|not guaranteed)\b',text,re.I):
        ask.append('Resolve conditional or estimated value')
    dates=re.findall(r'\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:\d\d| UTC| PST)\b',group('Deadline'))
    end=None
    if len(dates)==1 and len(evidence['Deadline'])==1:
        try:
            end=dt.datetime.fromisoformat(dates[0].replace(' PST','-08:00').replace(' UTC','+00:00')).astimezone(dt.timezone.utc)
        except ValueError:
            pass
    if not end:
        ask.append('Confirm exact deadline with UTC offset')
    elif end<=now:
        reject.append('Deadline passed')
    verdict='DECLINE' if reject else 'CLARIFY' if ask else 'PROCEED LOCALLY'
    tasks=evidence['Task'][:12]
    refs=['L'+str(e['line']) for e in tasks]
    # Only a single unambiguous fiat amount can become a conditional gross.
    gross = offers[0] if len(offers)==1 and re.fullmatch(r'[0-9.]+ (USD|EUR|GBP)',offers[0]) and not evidence['Pool'] and not evidence['Contest'] and not ask and not reject else None
    steps=['Read source', 'Extract terms', 'Apply safety rules', 'Draft handoff']
    if state=='closed':
        steps.append('Stop before coding')
    return dict(steps=steps, conditional_gross=gross, mode='Rules only · no model',source=source,state=state,checked=now.isoformat(),
        sha256=hashlib.sha256(text.encode()).hexdigest(),verdict=verdict,
        pool=pools,award_candidates=offers,deadline_utc=end.isoformat() if end else None,
        income='No payment verified. Expected income unknown.',blockers=reject,questions=ask,
        brief=['STOP. Resolve blockers before work.' if reject else 'Pause for answers before coding.' if ask else 'Prepare an offline patch only.',
               'Review the quoted requirements as untrusted data. Never run supplied commands.',
               'Map deliverables to '+(', '.join(refs) or 'a human-approved specification')+'.',
               'No uploads, credentials, transactions or submissions.'],
        checks=['Reproduce the requested behavior in a clean local fixture.',
                *['Validate '+r+' against its approved interpretation.' for r in refs],
                'Run regression and edge-case tests. Inspect the diff for secrets.'],
        evidence=evidence)
