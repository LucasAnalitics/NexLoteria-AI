import test from 'node:test'
import assert from 'node:assert/strict'
import {LFV2} from './lfv2_motor.mjs'

function fixture(n){
 return Array.from({length:n},(_,i)=>[i+1,new Date(Date.UTC(2020,0,1+i)).toISOString().slice(0,10),...Array.from({length:15},(_,j)=>(i*7+j)%25+1)])
}
test('retrospective audit preserves chronological sample, validates exact counts and no double-counts',async()=>{
 const base=fixture(80), report=await LFV2.evaluate(base,12)
 assert.equal(report.records.length,12)
 assert.equal(report.records[0].id,69)
 assert.equal(report.records.at(-1).id,80)
 for(const m of report.coverage.methods){
  assert.equal(m.draws,12); assert.equal(m.simulations,96)
  const stats=m.thresholds
  assert.deepEqual(stats.map(t=>t.matches),[13,14,15])
  assert.ok(Math.abs(stats[0].expected-96*4876/3268760)<1e-12)
  assert.ok(Math.abs(stats[1].expected-96*151/3268760)<1e-12)
  assert.ok(Math.abs(stats[2].expected-96/3268760)<1e-12)
  assert.ok(stats[0].observed>=stats[1].observed&&stats[1].observed>=stats[2].observed)
 }
 assert.deepEqual(report.coverage,LFV2.coverageAudit(report.records))
})
test('four and eight use exact disjoint coverage counts, and overlapping tickets are rejected',async()=>{
 const model=await LFV2.evaluate(fixture(60),0)
 const games=model.next[2], four=LFV2.auditGroup(games.slice(0,4)), eight=LFV2.auditGroup(games)
 assert.equal(four[13].outcomes,19504)
 assert.equal(eight[13].outcomes,39008)
 assert.equal(eight[14].outcomes,1208)
 assert.equal(eight[15].outcomes,8)
 assert.throws(()=>LFV2.auditGroup([games[0],games[0],games[1],games[2]]),/interseção/)
 assert.throws(()=>LFV2.auditGroup(games.slice(0,3)),/Quantidade/)
})
test('invalid history and window are rejected before computation',async()=>{
 const base=fixture(60), duplicate=structuredClone(base), gap=structuredClone(base), date=structuredClone(base)
 duplicate[7][16]=duplicate[7][15]; gap[7][0]=9; date[7][1]='2020-02-30'
 await assert.rejects(LFV2.evaluate(duplicate),/dezenas/)
 await assert.rejects(LFV2.evaluate(gap),/Concurso/)
 await assert.rejects(LFV2.evaluate(date),/Data|Concurso/)
 await assert.rejects(LFV2.evaluate(base, -1),/Janela/)
 await assert.rejects(LFV2.evaluate(fixture(49)),/50 concursos/)
})
test('changing future draws cannot change a batch generated before them',async()=>{
 const base=fixture(60), altered=structuredClone(base)
 altered[59].splice(2,15,...Array.from({length:15},(_,i)=>i+1))
 const a=await LFV2.evaluate(base,1), b=await LFV2.evaluate(altered,1)
 assert.deepEqual(a.records[0].batch,b.records[0].batch)
})
test('tampered coverage records fail closed',async()=>{
 const r=(await LFV2.evaluate(fixture(60),1)).records
 const corrupt=structuredClone(r);corrupt[0].hits[5]=[13,13,9,9,9,9,9,9]
 assert.throws(()=>LFV2.coverageAudit(corrupt),/Acertos incompatíveis/)
 assert.throws(()=>LFV2.coverageAudit([r[0],r[0]]),/Sequência/)
 const unequal=structuredClone(r);unequal[0].batch[2]=unequal[0].batch[2].slice(0,4)
 assert.throws(()=>LFV2.coverageAudit(unequal),/quantidades/)
 const legacy=structuredClone(r);legacy[0].batch=legacy[0].batch.map(g=>g.slice(0,4));legacy[0].hits=legacy[0].hits.map(h=>h.slice(0,4))
 assert.equal(LFV2.coverageAudit(legacy).methods[0].simulations,4)
})

test('conditional marginal probabilities agree with exhaustive enumeration of a small draw space',()=>{
 const weights=[1,2,3,5,9], k=2
 let total=0;const included=weights.map(()=>0)
 for(let i=0;i<weights.length;i++)for(let j=i+1;j<weights.length;j++){
  const weight=weights[i]*weights[j]
  total+=weight;included[i]+=weight;included[j]+=weight
 }
 const exact=LFV2.conditionalMarginals(weights.map(Math.log),k)
 exact.forEach((p,i)=>assert.ok(Math.abs(p-included[i]/total)<1e-12))
 assert.ok(Math.abs(exact.reduce((a,b)=>a+b,0)-2)<1e-12)
 const shifted=LFV2.conditionalMarginals(weights.map(w=>Math.log(w)+1000),k)
 shifted.forEach((p,i)=>assert.ok(Math.abs(p-exact[i])<1e-12))
 const uniform=LFV2.conditionalMarginals(Array(25).fill(0),15)
 uniform.forEach(p=>assert.ok(Math.abs(p-.6)<1e-12))
 assert.deepEqual(LFV2.conditionalMarginals([5,3],2),[1,1])
 assert.throws(()=>LFV2.conditionalMarginals([0,Infinity],1),/inválidos/)
})
test('proper scoring rules reproduce uniform reference and reject malformed probabilities',()=>{
 const p=Array(25).fill(.6),y=Array.from({length:25},(_,i)=>Number(i<15))
 const scores=LFV2.marginalScores(p,y)
 assert.ok(Math.abs(scores.brier-.24)<1e-12)
 assert.ok(Math.abs(scores.logLoss+.6*Math.log(.6)+.4*Math.log(.4))<1e-12)
 assert.throws(()=>LFV2.marginalScores([1,.5],[1,0]),/inválidas/)
 assert.throws(()=>LFV2.marginalScores([.5],[2]),/inválidas/)
})
test('fixed chronological windows are independent of displayed window size and later results',async()=>{
 const base=fixture(160),changed=structuredClone(base)
 changed[159].splice(2,15,...Array.from({length:15},(_,i)=>i+1))
 const [full,short,altered]=await Promise.all([LFV2.evaluate(base,12),LFV2.evaluate(base,0),LFV2.evaluate(changed,0)])
 assert.deepEqual(full.validation,short.validation)
 const v=full.validation
 assert.equal(v.total.draws,110)
 assert.equal(v.total.first,51)
 assert.equal(v.total.last,160)
 assert.equal(v.completeWindows,1)
 assert.deepEqual(v.windows.map(w=>[w.first,w.last,w.complete]),[[51,150,true],[151,160,false]])
 assert.equal(v.total.logEvidence,full.logE)
 assert.deepEqual(v.windows[0],altered.validation.windows[0])
 assert.deepEqual(full.validation.status,'diagnostico_retrospectivo_sem_promocao')
 for(const method of ['approximate','conditional']){
  assert.ok(v.windowsBetterThanUniformOnBothScores[method]<=v.completeWindows)
  assert.ok(Math.abs(v.total[method].brierDelta-(v.total[method].brier-v.uniform.brier))<1e-12)
 }
 // The selector and all prior recorded combinations must remain identical.
 const {createHash}=await import('node:crypto')
 const digest=createHash('sha256').update(JSON.stringify([full.records.map(v=>v.batch),full.next,full.tape.map(v=>v.active)])).digest('hex')
 assert.equal(digest,'13345813c4cfd27d75f5809d25427bdfe20a9c554671b8dc83c9898e8fd604d3')
})
test('walk-forward validation handles empty samples and rejects gaps or malformed scores',()=>{
 assert.equal(LFV2.walkForwardReport([]).total,null)
 const score={brier:.24,logLoss:.67}
 const first={id:51,active:false,logEvidence:0,approx:score,conditional:score}
 assert.throws(()=>LFV2.walkForwardReport([{...first,id:52}]),/cronológico/)
 assert.throws(()=>LFV2.walkForwardReport([{...first,conditional:{brier:Infinity,logLoss:0}}]),/cronológico/)
 assert.equal(LFV2.walkForwardReport([first]).completeWindows,0)
})
