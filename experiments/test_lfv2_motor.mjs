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
