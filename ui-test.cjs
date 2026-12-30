// Minimal DOM contract test. No browser or external traffic.
const assert=require('node:assert/strict')
const fs=require('node:fs')
class Element {
 constructor(){this.children=[];this.classList={toggle(){}}}
 append(e){this.children.push(e);if(this===els.sample&&!this.value)this.value=e.textContent}
 replaceChildren(){this.children=[]}
 click(){this.clicked=true}
}
const els=Object.fromEntries(['sample','hero','terms','more','input','report','run','save','mode'].map(k=>[k,new Element()]))
global.document={getElementById:id=>els[id],createElement:()=>new Element(),querySelectorAll:()=>[]}
const receipt=JSON.parse(fs.readFileSync('example.json'))
global.fetch=async url=>({ok:true,json:async()=>url==='/config'?{samples:JSON.parse(fs.readFileSync('fixtures.json'))}:receipt})
let saved
URL.createObjectURL=blob=>{saved=blob;return 'blob:test'}
require('./app.js')
setImmediate(async()=>{
 assert.equal(els.sample.children.length,7)
 assert.equal(els.hero.children[1].textContent,receipt.verdict)
 assert.equal(els.save.disabled,false)
 els.save.onclick()
 assert.deepEqual(JSON.parse(await saved.text()),receipt)
 els.input.oninput()
 assert.equal(els.save.disabled,true)
 console.log('DOM stub passed: sample, decision, JSON Blob, stale result reset')
})
