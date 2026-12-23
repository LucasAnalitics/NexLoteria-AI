// Offline LFV2 0.3 research protocol. No network, betting, or trusted timestamp service.
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { LFV2 } from './lfv2_motor.mjs'

const WINDOW=50
const LOG_THRESHOLD=Math.log(20)
const dateFormatter=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'})
const officialDay=now=>dateFormatter.format(new Date(now))
const BASELINE={brier:.24,logLoss:-(.6*Math.log(.6)+.4*Math.log(.4))}
const digest=bytes=>createHash('sha256').update(bytes).digest('hex')
const engineSha256=digest(readFileSync(new URL('./lfv2_motor.mjs',import.meta.url)))
const protocolSha256=digest(readFileSync(new URL(import.meta.url)))
function canonical(value){
 if(value===null||typeof value==='string'||typeof value==='boolean'||(typeof value==='number'&&Number.isFinite(value)))return JSON.stringify(value)
 if(Array.isArray(value))return '['+value.map(canonical).join(',')+']'
 if(value&&typeof value==='object'&&Object.getPrototypeOf(value)===Object.prototype)
  return '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}'
 throw Error('Valor não canônico.')
}
const hash=value=>digest(canonical(value))
const same=(a,b)=>canonical(a)===canonical(b)
const validHash=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)
const assert=(condition,message)=>{if(!condition)throw Error(message)}
function timestamp(now){
 assert(typeof now==='string'&&Number.isFinite(Date.parse(now))&&new Date(now).toISOString()===now,'Horário local inválido.')
 return now
}
const normalized=row=>[row[0],row[1],...row.slice(2).sort((a,b)=>a-b)]
function validRow(row,contest,priorDate){
 assert(Array.isArray(row)&&row.length===17&&row[0]===contest&&typeof row[1]==='string'&&row[1]>=priorDate&&/^\d{4}-\d{2}-\d{2}$/.test(row[1]),'Resultado fora da sequência ou data inválida.')
 const d=new Date(row[1]+'T00:00:00Z')
 assert(Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===row[1],'Data inválida.')
 assert(new Set(row.slice(2)).size===15&&row.slice(2).every(n=>Number.isInteger(n)&&n>=1&&n<=25),'Dezenas inválidas.')
 assert(same(row,normalized(row)),'Resultado não canônico.')
}
const historyHash=history=>hash(history.map(normalized))
function validateHistory(history){
 LFV2.validateHistory(history)
 assert(history.length>=101,'Histórico requer ao menos 101 concursos.')
 return history.map(normalized)
}
function configFrom(anchor,now){
 return {protocol:'lfv2-0.3-prospective-50-v1',engineSha256,protocolSha256,
  createdAt:now,anchor,start:anchor.contest+1,end:anchor.contest+WINDOW,window:WINDOW,nodeVersion:process.version,drawTimeZone:'America/Sao_Paulo',
  primary:{metric:'conditional_joint_log_evidence',logThreshold:LOG_THRESHOLD,alpha:.05,evaluateOnlyAtEnd:true},
  secondary:['conditional_brier','conditional_marginal_log_loss','approximate_brier','approximate_marginal_log_loss'],
  selection:'diagnostic_only',timestampStatus:'local_unwitnessed',source:'manual_history_declared_not_authenticated'}
}
export function createStudy(history,now){
 const rows=validateHistory(history);timestamp(now)
 const last=rows.at(-1)
 assert(last[1]<=officialDay(now),'Histórico contém data posterior ao registro local.')
 const config=configFrom({contest:last[0],date:last[1],historySha256:historyHash(rows)},now)
 return {config,genesisSha256:hash(config),rounds:[],pending:null}
}
function validateForecast(f){
 assert(f&&typeof f.active==='boolean'&&Array.isArray(f.logWeights)&&f.logWeights.length===25&&f.logWeights.every(Number.isFinite),'Modelo congelado inválido.')
 for(const label of ['approximate','conditional']){
  const p=f[label]
  assert(Array.isArray(p)&&p.length===25&&p.every(v=>v>0&&v<1)&&Math.abs(p.reduce((a,b)=>a+b,0)-15)<1e-7,'Marginais inválidas.')
 }
 const expected=LFV2.conditionalMarginals(f.logWeights,15)
 assert(expected.every((p,i)=>Math.abs(p-f.conditional[i])<1e-12),'Marginais condicionais divergentes.')
}
function score(f,row){
 const actual=Array.from({length:25},(_,i)=>Number(row.slice(2).includes(i+1)))
 return {approximate:LFV2.marginalScores(f.approximate,actual),conditional:LFV2.marginalScores(f.conditional,actual),logEvidence:LFV2.jointEvidence(f.logWeights,row.slice(2))}
}
function signed(payload){return {payload,sha256:hash(payload)}}
function verifySigned(entry){
 assert(entry&&entry.payload&&validHash(entry.sha256)&&hash(entry.payload)===entry.sha256,'Hash de compromisso ou resultado divergente.')
 return entry.payload
}
function verifyCommitment(entry,study,contest,previousHash,previousTime,previousDate){
 const p=verifySigned(entry)
 assert(p.studySha256===study.genesisSha256&&p.contest===contest&&p.previousSha256===previousHash&&validHash(p.historySha256),'Cadeia do compromisso inválida.')
 assert(timestamp(p.createdAt)>=previousTime&&officialDay(p.createdAt)>=previousDate,'Registro local fora de ordem.')
 validateForecast(p.forecast)
 return p
}
function verifyChain(study){
 assert(study&&study.config&&Array.isArray(study.rounds)&&study.rounds.length<=WINDOW,'Estudo inválido.')
 const c=study.config,anchor=c.anchor
 assert(anchor&&Number.isSafeInteger(anchor.contest)&&anchor.contest>=101&&validHash(anchor.historySha256)&&typeof anchor.date==='string','Âncora inválida.')
 const anchorDate=new Date(anchor.date+'T00:00:00Z')
 assert(/^\d{4}-\d{2}-\d{2}$/.test(anchor.date)&&Number.isFinite(anchorDate.getTime())&&anchorDate.toISOString().slice(0,10)===anchor.date,'Data da âncora inválida.')
 timestamp(c.createdAt)
 assert(anchor.date<=officialDay(c.createdAt)&&same(c,configFrom(anchor,c.createdAt))&&hash(c)===study.genesisSha256,'Configuração, versão do código ou âncora divergente.')
 let previousHash=study.genesisSha256,previousTime=c.createdAt,previousDate=anchor.date
 for(const [i,r] of study.rounds.entries()){
  const contest=c.start+i
  const p=verifyCommitment(r.commitment,study,contest,previousHash,previousTime,previousDate)
  const q=verifySigned(r.result)
  assert(q.commitmentSha256===r.commitment.sha256&&q.studySha256===study.genesisSha256&&q.contest===contest,'Resultado não corresponde ao compromisso.')
  assert(timestamp(q.observedAt)>=p.createdAt,'Resultado registrado antes do compromisso.')
  validRow(q.row,contest,previousDate)
  assert(q.row[1]>=officialDay(p.createdAt)&&q.row[1]<=officialDay(q.observedAt),'Data do sorteio incompatível com o registro local.')
  assert(same(q.scores,score(p.forecast,q.row)),'Pontuações divergentes do compromisso.')
  previousHash=r.result.sha256;previousTime=q.observedAt;previousDate=q.row[1]
 }
 if(study.pending!==null){
  assert(study.rounds.length<WINDOW,'Janela já encerrada.')
  verifyCommitment(study.pending,study,c.start+study.rounds.length,previousHash,previousTime,previousDate)
 }
 return {previousHash,previousTime,previousDate}
}
function verifyHistory(study,history,extra=0){
 const rows=validateHistory(history),base=study.config.anchor.contest
 assert(rows.length===base+study.rounds.length+extra,'Importe apenas o histórico esperado, sem saltar concursos.')
 assert(historyHash(rows.slice(0,base))===study.config.anchor.historySha256,'Histórico inicial alterado.')
 for(const [i,r] of study.rounds.entries()){
  assert(r.commitment.payload.historySha256===historyHash(rows.slice(0,base+i))&&same(r.result.payload.row,rows[base+i]),'Histórico comprometido foi alterado.')
 }
 if(study.pending)assert(study.pending.payload.historySha256===historyHash(rows.slice(0,base+study.rounds.length)),'Histórico do compromisso alterado.')
 return rows
}
export async function commitNext(study,history,now){
 const {previousHash,previousTime,previousDate}=verifyChain(study)
 assert(study.pending===null,'Já existe compromisso para este concurso.')
 assert(study.rounds.length<WINDOW,'Janela já encerrada.')
 assert(timestamp(now)>=previousTime&&officialDay(now)>=previousDate,'Registro local fora de ordem.')
 const rows=verifyHistory(study,history)
 const forecast=await LFV2.forecastNext(rows);validateForecast(forecast)
 const pending=signed({studySha256:study.genesisSha256,contest:study.config.start+study.rounds.length,historySha256:historyHash(rows),previousSha256:previousHash,createdAt:now,forecast})
 return {...study,pending}
}
export function resolveNext(study,history,now){
 verifyChain(study)
 assert(study.pending!==null,'Registre o compromisso antes de importar o resultado.')
 const rows=verifyHistory(study,history,1),p=study.pending.payload,row=rows.at(-1)
 assert(row[0]===p.contest&&timestamp(now)>=p.createdAt&&row[1]>=officialDay(p.createdAt)&&row[1]<=officialDay(now),'Data ou sequência incompatível com o compromisso.')
 const result=signed({studySha256:study.genesisSha256,contest:p.contest,commitmentSha256:study.pending.sha256,observedAt:now,row,scores:score(p.forecast,row)})
 const next={...study,rounds:[...study.rounds,{commitment:study.pending,result}],pending:null}
 verifyChain(next)
 return next
}
export function report(study){
 const {previousHash}=verifyChain(study)
 const n=study.rounds.length,complete=n===WINDOW
 const scores=study.rounds.map(r=>r.result.payload.scores)
 const average=(model,key)=>n?scores.reduce((s,r)=>s+r[model][key],0)/n:null
 const metrics=Object.fromEntries(['approximate','conditional'].map(model=>[model,{brier:average(model,'brier'),logLoss:average(model,'logLoss')}]))
 const logEvidence=scores.reduce((a,r)=>a+r.logEvidence,0)
 const thresholdMet=complete?logEvidence>=LOG_THRESHOLD:null
 const secondaryImproved=complete?metrics.conditional.brier<BASELINE.brier&&metrics.conditional.logLoss<BASELINE.logLoss:null
 return {protocol:study.config.protocol,genesisSha256:study.genesisSha256,latestResolvedSha256:previousHash,
  first:study.config.start,last:study.config.end,completed:n,remaining:WINDOW-n,pendingContest:study.pending?.payload.contest??null,pendingSha256:study.pending?.sha256??null,
  uniform:BASELINE,metrics,logEvidence,finalThresholdMet:thresholdMet,finalSecondaryImproved:secondaryImproved,
  status:complete?(thresholdMet&&secondaryImproved?'sinal_para_revisao_sem_testemunho':'criterios_nao_atendidos'):'janela_em_andamento',
  note:'Compromissos locais detectam alterações quando o hash original é preservado; não provam que o registro antecedeu o sorteio ou que a fonte manual é autêntica. Não há promoção automática nem aposta; a inferência depende de sorteios uniformes independentes, regra congelada e validação temporal externa.'}
}
export async function auditStudy(study,history){
 verifyChain(study)
 const rows=verifyHistory(study,history),base=study.config.anchor.contest
 const commitments=[...study.rounds.map(r=>r.commitment),...(study.pending?[study.pending]:[])]
 for(const [i,entry] of commitments.entries()){
  const next=await LFV2.forecastNext(rows.slice(0,base+i))
  assert(same(next,entry.payload.forecast),'O motor congelado não reproduziu o compromisso '+entry.payload.contest)
 }
 return {...report(study),reproducedCommitments:commitments.length}
}
