import test from 'node:test'
import assert from 'node:assert/strict'
import {createStudy,commitNext,resolveNext,report,auditStudy} from './lfv2_prospective.mjs'
import {LFV2} from './lfv2_motor.mjs'
const fixture=n=>Array.from({length:n},(_,i)=>[i+1,new Date(Date.UTC(2020,0,1+i)).toISOString().slice(0,10),...Array.from({length:15},(_,j)=>(i*7+j)%25+1)])
const at=(row,hour='12')=>row[1]+'T'+hour+':00:00.000Z'

test('commits only the next contest, scores the newly appended result and reproduces the forecast',async()=>{
 const rows=fixture(103),base=rows.slice(0,101)
 const fresh=createStudy(base,at(rows[100]))
 assert.equal(fresh.config.start,102);assert.equal(fresh.config.end,151)
 const pending=await commitNext(fresh,base,at(rows[101]))
 const result=report(pending)
 assert.equal(result.pendingContest,102);assert.equal(result.completed,0)
 assert.equal(result.finalThresholdMet,null)
 assert.equal(pending.pending.payload.forecast.approximate.length,25)
 assert.equal('games' in pending.pending.payload.forecast,false)
 const r=resolveNext(pending,rows.slice(0,102),at(rows[101],'20'))
 assert.equal(report(r).completed,1)
 assert.equal(report(r).pendingContest,null)
 assert.equal(report(r).finalThresholdMet,null)
 assert.equal(report(r).metrics.conditional.brier,r.rounds[0].result.payload.scores.conditional.brier)
 assert.equal((await auditStudy(r,rows.slice(0,102))).reproducedCommitments,1)
 const second=await commitNext(r,rows.slice(0,102),at(rows[102]))
 assert.equal(second.pending.payload.previousSha256,r.rounds[0].result.sha256)
 assert.equal((await auditStudy(second,rows.slice(0,102))).reproducedCommitments,2)
})

test('rejects duplicate commitments, missing results, gaps, historical edits and backdated results',async()=>{
 const rows=fixture(103),base=rows.slice(0,101),study=createStudy(base,at(rows[100]))
 assert.throws(()=>resolveNext(study,rows.slice(0,102),at(rows[101])),/Registre/)
 await assert.rejects(commitNext(study,rows.slice(0,102),at(rows[101])),/histórico esperado/)
 const altered=structuredClone(base);altered[0][2]=25
 await assert.rejects(commitNext(study,altered,at(rows[101])),/alterado|dezenas/)
 const pending=await commitNext(study,base,at(rows[101]))
 await assert.rejects(commitNext(pending,base,at(rows[101])),/Já existe/)
 assert.throws(()=>resolveNext(pending,base,at(rows[101],'20')),/histórico esperado/)
 assert.throws(()=>resolveNext(pending,rows,at(rows[102],'20')),/histórico esperado/)
 assert.throws(()=>resolveNext(pending,rows.slice(0,102),at(rows[100],'20')),/incompatível/)
 const bad=structuredClone(pending);bad.pending.payload.forecast.approximate[0]+=.01
 assert.throws(()=>report(bad),/Hash/)
 const changedConfig=structuredClone(pending);changedConfig.config.window=49
 assert.throws(()=>report(changedConfig),/Configuração/)
 const gap=structuredClone(rows.slice(0,102));gap[101][0]=103
 assert.throws(()=>resolveNext(pending,gap,at(rows[101],'20')),/Concurso/)
})

test('rejects changed resolved scores, chain alterations and mismatched history during replay',async()=>{
 const rows=fixture(103),base=rows.slice(0,101)
 const pending=await commitNext(createStudy(base,at(rows[100])),base,at(rows[101]))
 const r=resolveNext(pending,rows.slice(0,102),at(rows[101],'20'))
 const corrupt=structuredClone(r);corrupt.rounds[0].result.payload.scores.logEvidence=0
 assert.throws(()=>report(corrupt),/Hash/)
 const altered=structuredClone(rows.slice(0,102));altered[101].splice(2,15,...Array.from({length:15},(_,i)=>i+1))
 await assert.rejects(auditStudy(r,altered),/alterado/)
})

test('synthetic 50-contest study only evaluates thresholds at closure and refuses the 51st',async()=>{
 const rows=fixture(152)
 let study=createStudy(rows.slice(0,101),at(rows[100]))
 for(let i=101;i<151;i++){
  study=await commitNext(study,rows.slice(0,i),at(rows[i]))
  study=resolveNext(study,rows.slice(0,i+1),at(rows[i],'20'))
  if(i<150)assert.equal(report(study).finalThresholdMet,null)
 }
 const final=report(study)
 assert.equal(final.completed,50);assert.equal(final.remaining,0)
 assert.equal(typeof final.finalThresholdMet,'boolean')
 assert.ok(['sinal_para_revisao_sem_testemunho','criterios_nao_atendidos'].includes(final.status))
 assert.equal((await auditStudy(study,rows.slice(0,151))).reproducedCommitments,50)
 await assert.rejects(commitNext(study,rows.slice(0,151),at(rows[151])),/encerrada/)
})

test('forecast-only path matches engine probabilities without generating games',async()=>{
 const base=fixture(110)
 const forecast=await LFV2.forecastNext(base),existing=await LFV2.evaluate(base,0)
 assert.deepEqual(forecast.approximate,existing.probs)
 assert.equal(forecast.active,existing.active)
 assert.equal(Object.hasOwn(forecast,'next'),false)
 assert.ok(Math.abs(forecast.conditional.reduce((a,b)=>a+b,0)-15)<1e-9)
})

test('offline CLI saves a local commitment, audits it and cannot overwrite an existing study',async()=>{
 const fs=await import('node:fs'),os=await import('node:os'),path=await import('node:path')
 const {fileURLToPath}=await import('node:url'),{spawnSync}=await import('node:child_process')
 const folder=fs.mkdtempSync(path.join(os.tmpdir(),'lfv2-prospective-'))
 try{
  // Generate strictly historical synthetic input relative to the current clock.
  const rows=fixture(101)
  rows.forEach((r,i)=>r[1]=new Date(Date.now()-(120-i)*86400000).toISOString().slice(0,10))
  const base=path.join(folder,'base.json'),file=path.join(folder,'study.json')
  fs.writeFileSync(base,JSON.stringify({rows}))
  const cli=fileURLToPath(new URL('./lfv2_prospective_cli.mjs',import.meta.url))
  const run=(...args)=>spawnSync(process.execPath,[cli,...args],{encoding:'utf8'})
  const start=run('start',base,file)
  assert.equal(start.status,0,start.stderr);assert.equal(JSON.parse(start.stdout).pendingContest,102)
  const data=fs.readFileSync(file)
  assert.notEqual(run('start',base,file).status,0)
  assert.deepEqual(fs.readFileSync(file),data)
  const result=run('audit',base,file)
  assert.equal(result.status,0,result.stderr);assert.equal(JSON.parse(result.stdout).reproducedCommitments,1)
 }finally{fs.rmSync(folder,{recursive:true,force:true})}
})
