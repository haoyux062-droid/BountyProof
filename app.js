const $=id=>document.getElementById(id), report=$('report')
let receipt, samples, kind='text'
function add(tag,text,parent=report,cls=''){
 const el=document.createElement(tag)
 el.textContent=text
 el.className=cls
 parent.append(el)
 return el
}
const hero=$('hero')
function clear(){
 receipt=null
 report.replaceChildren()
 hero.replaceChildren()
 $('more').hidden=true
 $('more').open=false
 $('save').disabled=true
}
function show(r){
 $('more').hidden=false
 const first=r.evidence.Award.some(e=>/^first place:/i.test(e.quote))&&r.award_candidates.length===1
 if(r.trace){
  add('span',r.trace.transport+' · HTTP '+r.trace.status,hero)
  add('h3','Issue #'+r.trace.resource.split('/').pop()+' · '+r.state,hero,'trace')
  add('small',r.cache||'Issue identity checked',hero)
  add('p',r.trace.resource,report)
 }else{
  const row=add('div','',hero,'row')
  const metrics=[['Prize pool',r.pool],[first?'First prize':'Listed reward',r.award_candidates]]
  for(const [title,val] of metrics){
   if(!val.length)continue
   const box=add('div','',row,'metric')
   const x=val[0].replace(/^([\d.]+) \$ \(unspecified\)$/,(_,n)=>'$'+Number(n).toLocaleString('en-US',{maximumFractionDigits:10}))
   add('b',val.length===1?x:'Unverified',box,x.length>8?'long':'')
   add('span',title,box)
  }
  add('p',r.income)
  if(r.conditional_gross)add('p','Conditional gross · '+r.conditional_gross)
 }
 add('h2',r.verdict,hero,r.blockers.length?'stop':r.questions.length?'warn':'')
 let reason=r.blockers[0]||r.questions[0]||'Payment depends on acceptance of the work.'
 if(r.state==='closed')reason='The issue is closed. Skip the work.'
 else if(r.blockers.length && r.evidence.Sensitive.length)reason='The listing asks for sensitive data or an unsafe override.'
 else if(r.blockers.length && r.blockers.some(x=>x.includes('payment required'))&&r.blockers.some(x=>x.includes('AI-assisted')))reason=(r.evidence.Fees.map(e=>e.quote).join(' ').match(/Entry fee: [^.]+/i)?.[0]||'Entry fee required')+' · AI assistance prohibited.'
 else if(first&&!r.blockers.length)reason='Only the winner gets paid. Confirm the currency first.'
 add('p',reason,hero).id='why'
 add('small','DEADLINE · '+(r.deadline_utc||'Unconfirmed'))
 function list(title,items){
  if(!items.length)return
  add('h3',title)
  const ul=add('ul','')
  items.forEach(t=>add('li',t,ul))
 }
 list('Stop conditions',r.blockers)
 list('Ask before committing',r.questions.map(q=>first&&q.startsWith('Verify a single')?'Which dollar currency applies, and who pays the winner?':q))

 add('h3','Source evidence')
 for(const [key,entries] of Object.entries(r.evidence)){
  const d=add('details','')
  d.open=['Task','Award','Pool','Issue status'].includes(key)
  add('summary',key+' · '+(entries.length||'No match'),d)
  entries.forEach(e=>add('blockquote',(e.line==='API'?'API':'L'+e.line)+'  '+e.quote,d))
 }
 list('Codex brief · draft only',r.brief)
 list('Local acceptance',r.checks)
 add('small',r.source+' · '+r.checked+' · SHA256 '+r.sha256).id='source'

 receipt=r
 $('save').disabled=false
}
async function run(){
 clear()
 const controls=['run','input','sample']
 controls.forEach(k=>$(k).disabled=true)
 add('p','Checking terms…',hero)
 try{
  const res=await fetch('/audit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,input:$('input').value})})

  const r=await res.json()
  report.replaceChildren()
  hero.replaceChildren()
  if(!res.ok)add('p',r.error,hero)
  else show(r)
 }catch{hero.textContent='Service unavailable.'}
 finally{controls.forEach(k=>$(k).disabled=false)}
}
$('save').onclick=()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}))
 a.download='bountyproof.json'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
$('input').oninput=clear
const github='GitHub · CPython #100000'
$('sample').onchange=()=>{
 clear()
 const key=$('sample').value
 kind=key===github?'issue':'text'
 $('input').value=kind==='issue'?'https://github.com/python/cpython/issues/100000':samples[key]||''
 $('terms').open=!$('input').value
 if(kind==='text'&&$('input').value)run()
}
$('run').onclick=run
fetch('/config').then(r=>r.json()).then(c=>{
 samples=c.samples
 $('input').readOnly=c.sprite
 $('mode').textContent+=c.sprite?' · Sprite mode':' · Local mode'
 for(const k of [...Object.keys(samples),github])add('option',k,$('sample'))
 if(!c.sprite)add('option','Paste public terms',$('sample'))
 $('sample').onchange()
})
