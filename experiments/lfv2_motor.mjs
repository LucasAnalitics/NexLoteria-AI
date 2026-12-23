// CPython Random.seed(str, version=2) and MT19937, aligned with lf-v1.
async function stream(label){
 const bytes=new TextEncoder().encode(label)
 const raw=[...bytes,...new Uint8Array(await crypto.subtle.digest('SHA-512',bytes))].reverse()
 const keys=[]
 for(let i=0;i<raw.length;i+=4)keys.push(raw[i]|raw[i+1]<<8|raw[i+2]<<16|raw[i+3]<<24)
 const m=new Uint32Array(624)
 m[0]=19650218
 const mix=(n,k)=>Math.imul(n^(n>>>30),k)
 for(let i=1;i<624;i++)m[i]=mix(m[i-1],1812433253)+i
 let i=1
 for(let k=0;k<1247;k++){
  let j=k%keys.length
  m[i]=(m[i]^mix(m[i-1],k<624?1664525:1566083941))+(k<624?keys[j]+j:-i)
  if(++i===624){m[0]=m[623];i=1}
 }
 m[0]=0x80000000;i=624
 function word(){
  if(i===624){
   for(let j=0;j<624;j++){
    let x=(m[j]&0x80000000)|(m[(j+1)%624]&0x7fffffff)
    m[j]=m[(j+397)%624]^(x>>>1)^((x&1)?0x9908b0df:0)
   }
   i=0
  }
  let x=m[i++];x^=x>>>11;x^=(x<<7)&0x9d2c5680;x^=(x<<15)&0xefc60000
  return (x^(x>>>18))>>>0
 }
 return ()=>((word()>>>5)*67108864+(word()>>>6))/9007199254740992
}
async function portfolio(base,end,weighted,count=4){
 const rng=await stream('lf-v1-'+(end+1)+'-'+(weighted?'True':'False'))
 const w=Array(26).fill(12)
 for(const row of base.slice(end-50,end))for(const n of row.slice(2))w[n]++
 const out=[]
 for(let k=0;k<100&&out.length<count;k++){
  const a=Array.from({length:25},(_,i)=>[i+1,-Math.log(1-rng())/(weighted?w[i+1]:1)])
   .sort((a,b)=>a[1]-b[1]).slice(0,15).map(x=>x[0]).sort((a,b)=>a-b)
  if(!out.some(g=>String(g)===String(a)))out.push(a)
 }
 if(out.length!==count)throw Error('Falha na geração')
 return out
}

const LFV2=(()=>{
const nums=Array.from({length:25},(_,i)=>i+1)
const overlap=(a,b)=>a.filter(n=>b.includes(n)).length
function sample(p,id,cap){
 let seed=Math.imul(id,2654435761)>>>0
 function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296}
 const games=[]
 for(let t=0;t<2000&&games.length<8;t++){
  const g=nums.map((n,j)=>[n,-Math.log(random())/p[j]]).sort((x,y)=>x[1]-y[1]).slice(0,15).map(x=>x[0]).sort((a,b)=>a-b)
  if(games.every(h=>overlap(g,h)<=cap))games.push(g)
 }
 if(games.length!==8)throw Error('Falha de cobertura no concurso '+id)
 return games
}
// Probability ratio for a subset of size 15, normalized by the elementary symmetric polynomial.
function evidence(z,actual){
 const dp=new Float64Array(16); dp[0]=1
 for(const score of z){
  const weight=Math.exp(score)
  for(let j=15;j>0;j--)dp[j]+=dp[j-1]*weight
 }
 return actual.reduce((s,n)=>s+z[n-1],0)+Math.log(3268760)-Math.log(dp[15])
}
function eligible(tape,total,logE){
 return tape.length>=100&&logE>=Math.log(20)&&total<.24*tape.length&&tape.slice(-100).reduce((s,r)=>s+r.raw,0)<24
}
function diagnostics(sets){
 const n=sets.length,lf=[0],tests=[]
 for(let i=1;i<=n;i++)lf[i]=lf[i-1]+Math.log(i)
 const C=(a,b)=>lf[a]-lf[b]-lf[a-b]
 function exact(low,high,obs,fn){
  const t=fn(obs)+1e-8
  let s=0
  for(let i=low;i<=high;i++){let x=fn(i);if(x<=t)s+=Math.exp(x)}
  return Math.min(1,s)
 }
 let entropy=0
 for(const digit of nums){
  const x=sets.map(s=>+s.has(digit)),count=x.reduce((a,b)=>a+b,0),f=count/n
  for(const v of [f,1-f])if(v>0)entropy-=v*Math.log2(v)/25
  const p=exact(0,n,count,k=>C(n,k)+k*Math.log(.6)+(n-k)*Math.log(.4))
  tests.push({digit,lag:0,measure:f,p})
  for(const lag of [1,5,20,50]){
   let a=0,b=0,h=0,m=0
   for(let i=0;i+lag<n;i++)if(Math.floor(i/lag)%2===0){
    m++;a+=x[i];b+=x[i+lag];h+=x[i]*x[i+lag]
   }
   const den=Math.sqrt(a*(m-a)*b*(m-b))
   const p=exact(Math.max(0,a+b-m),Math.min(a,b),h,k=>C(a,k)+C(m-a,b-k)-C(m,b))
   tests.push({digit,lag,measure:den?(h*m-a*b)/den:null,p,m})
  }
 }
 tests.sort((a,b)=>a.p-b.p)
 let max=0
 tests.forEach((t,i)=>{max=Math.max(max,Math.min(1,t.p*(tests.length-i)));t.adjusted=max})
 return {entropy,tests,flags:tests.filter(t=>t.adjusted<=.05).length}
}
async function evaluate(base,windowSize=500,forecastOnly=false){
 validateHistory(base)
 if(!Number.isInteger(windowSize)||windowSize<0)throw Error("Janela inválida.")
 const sets=base.map(row=>new Set(row.slice(2)))
 const w=[0,0,0,0],sizes=[1,5,20,50],freq=sizes.map(()=>Array(26).fill(0))
 const records=[],tape=[],validationRows=[];let total=0,logE=0
 for(let i=0;i<=base.length;i++){
  if(i>=50){
   const x=nums.map(n=>sizes.map((s,k)=>freq[k][n]/s-.6))
   const z=x.map(features=>features.reduce((s,v,j)=>s+v*w[j],0))
   let lo=-30,hi=30
   const prob=b=>z.map(v=>1/(1+Math.exp(-v-b)))
   for(let j=0;j<36;j++){
    const b=(lo+hi)/2
    if(prob(b).reduce((a,b)=>a+b,0)<15)lo=b;else hi=b
   }
   const p=prob((lo+hi)/2)
   const active=eligible(tape,total,logE)
   // Prospective research needs frozen marginal probabilities, not simulated games.
   if(i===base.length&&forecastOnly)return {approximate:p,conditional:conditionalMarginals(z,15),logWeights:z,active}
   let batch
   if(i>=base.length-windowSize){
    batch=[sample(p,i+1,10),sample(p,i+1,14),sample(nums.map(()=>.6),i+1,10),await portfolio(base,i,true,8),await portfolio(base,i,false,8)]
    batch.push(batch[active?0:2])
    if(i===base.length)return {records,next:batch,weights:w,probs:p,tape,logE,active,diag:diagnostics(sets),coverage:coverageAudit(records),validation:walkForwardReport(validationRows)}
   }
   const actual=base[i].slice(2),err=p.map((v,j)=>Number(sets[i].has(j+1))-v)
   const raw=err.reduce((s,v)=>s+v*v,0)/25
   tape.push({id:i+1,active,raw,used:active?raw:.24,logBefore:logE})
   const logEvidence=evidence(z,actual)
   const outcomes=nums.map(n=>Number(sets[i].has(n)))
   if(!forecastOnly)validationRows.push({id:i+1,active,logEvidence,approx:marginalScores(p,outcomes),
    conditional:marginalScores(conditionalMarginals(z,15),outcomes)})
   total+=raw;logE+=logEvidence
   if(batch)records.push({id:i+1,brier:err.reduce((s,v)=>s+v*v,0)/25,hits:batch.map(g=>g.map(a=>overlap(a,actual))),batch})
   // Cross-entropy gradient with intercept calibrated to a total of 15.
   w.forEach((v,j)=>w[j]=.999*v+.08*err.reduce((s,e,k)=>s+e*x[k][j],0)/25)
  }
  sizes.forEach((s,k)=>{
   for(const n of sets[i])freq[k][n]++
   if(i>=s)for(const n of sets[i-s])freq[k][n]--
  })
 }
}
const names=['LF-v2','LF-v2 sem limite','Uniforme com limite','LF-v1','Uniforme','Seletor 0.3']
function stats(records){
 return names.map((name,j)=>{
 const hits=records.flatMap(r=>r.hits[j])
 return [name,...[11,12,13,14,15].map(n=>hits.filter(h=>h===n).length),records.filter(r=>Math.max(...r.hits[j])>=13).length]
 })
}


// Audit for the three portfolios with pairwise overlap at most ten.
// For >=13 matches a draw cannot reach the threshold for two such tickets:
// the intersection would have to be >= 2*13 - 15 = 11.
const COVERAGE_THRESHOLD_COUNTS=Object.freeze({13:4876,14:151,15:1})
const DRAW_SPACE=3268760
const auditGroup=(games)=>{
 if(!Array.isArray(games)||![4,8].includes(games.length))throw Error('Quantidade de simulações inválida.')
 if(games.some(g=>!Array.isArray(g)||g.length!==15||g.some((n,i)=>!Number.isInteger(n)||n<1||n>25||(i>0&&n<=g[i-1]))))
  throw Error('Combinação inválida na auditoria de cobertura.')
 if(games.some((g,i)=>games.slice(i+1).some(h=>overlap(g,h)>10)))throw Error('Cobertura não disjunta: interseção maior que dez.')
 return Object.fromEntries([13,14,15].map(t=>[t,{outcomes:games.length*COVERAGE_THRESHOLD_COUNTS[t],probability:games.length*COVERAGE_THRESHOLD_COUNTS[t]/DRAW_SPACE}]))
}
function coverageAudit(records){
 if(!Array.isArray(records))throw Error('Registros de cobertura inválidos.')
 const methods=[0,2,5].map(j=>{
  const thresholds=[13,14,15].map(matches=>({matches,observed:0,expected:0}))
  let previous=0,simulations=0
  for(const r of records){
   if(!Number.isInteger(r.id)||r.id<=previous||!Array.isArray(r.batch)||r.batch.length!==6||!Array.isArray(r.hits)||r.hits.length!==6)
    throw Error('Sequência inválida de concursos na auditoria.')
   if(!r.batch.every(g=>Array.isArray(g)&&g.length===r.batch[0].length)||!r.hits.every(h=>Array.isArray(h)&&h.length===r.batch[0].length))
    throw Error('Métodos com quantidades diferentes na auditoria.')
   if(JSON.stringify(r.batch[5])!==JSON.stringify(r.batch[0])&&JSON.stringify(r.batch[5])!==JSON.stringify(r.batch[2]))
    throw Error('Seletor incompatível com métodos auditados.')
   previous=r.id
   const games=r.batch[j], hits=r.hits[j], coverage=auditGroup(games)
   if(!Array.isArray(hits)||hits.length!==games.length||hits.some(h=>!Number.isInteger(h)||h<5||h>15)||hits.filter(h=>h>=13).length>1)
    throw Error('Acertos incompatíveis com a cobertura disjunta.')
   simulations+=games.length
   for(const t of thresholds){
    t.observed+=Number(hits.some(h=>h>=t.matches))
    t.expected+=coverage[t.matches].probability
   }
  }
  return {method:names[j],draws:records.length,simulations,thresholds}
 })
 return {model:'uniforme_independente',drawSpace:DRAW_SPACE,methods,note:'Contagens por concurso, não por jogo; expectativa sob sorteios uniformes e independentes. Resultado histórico não comprova previsão.'}
}
function validateHistory(base){
 if(!Array.isArray(base)||base.length<50)throw Error('São necessários pelo menos 50 concursos consecutivos.')
 let previous=''
 for(const [i,row] of base.entries()){
  if(!Array.isArray(row)||row.length!==17||row[0]!==i+1||typeof row[1]!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(row[1])||row[1]<previous)
   throw Error('Concurso ou data inválida no histórico: '+(i+1))
  const date=new Date(row[1]+'T00:00:00Z')
  if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==row[1]||new Set(row.slice(2)).size!==15||row.slice(2).some(n=>!Number.isInteger(n)||n<1||n>25))
   throw Error('Data ou dezenas inválidas no histórico: '+(i+1))
  previous=row[1]
 }
}

// Log-space elementary symmetric polynomials for a fixed-size subset law.
// This is the exact marginal law corresponding to the existing auxiliary
// evidence model exp(sum(z_i)), not the current game's sampling distribution.
function conditionalMarginals(logWeights,k){
 if(!Array.isArray(logWeights)||!Number.isInteger(k)||k<1||k>logWeights.length||logWeights.some(v=>!Number.isFinite(v)))
  throw Error('Parâmetros inválidos da distribuição condicional.')
 const n=logWeights.length
 if(k===n)return Array(n).fill(1)
 const max=Math.max(...logWeights), z=logWeights.map(v=>v-max)
 const add=(a,b)=>{
  if(a===-Infinity)return b
  if(b===-Infinity)return a
  const m=Math.max(a,b)
  return m+Math.log1p(Math.exp(Math.min(a,b)-m))
 }
 const start=()=>[0,...Array(k).fill(-Infinity)]
 const extend=(previous,w)=>{
  const out=previous.slice()
  for(let j=1;j<=k;j++)out[j]=add(previous[j],previous[j-1]+w)
  return out
 }
 const prefix=[start()],suffix=Array(n+1)
 for(let i=0;i<n;i++)prefix.push(extend(prefix[i],z[i]))
 suffix[n]=start()
 for(let i=n-1;i>=0;i--)suffix[i]=extend(suffix[i+1],z[i])
 const normalizer=prefix[n][k]
 if(!Number.isFinite(normalizer))throw Error('Normalizador condicional inválido.')
 return z.map((w,i)=>{
  let rest=-Infinity
  for(let j=0;j<k;j++)rest=add(rest,prefix[i][j]+suffix[i+1][k-1-j])
  return Math.max(0,Math.min(1,Math.exp(w+rest-normalizer)))
 })
}
function marginalScores(probabilities,actual){
 if(probabilities.length!==actual.length||!actual.length||actual.some(y=>y!==0&&y!==1)||probabilities.some(p=>!(p>0&&p<1)))
  throw Error('Probabilidades inválidas na avaliação marginal.')
 let squared=0,loss=0
 for(let i=0;i<actual.length;i++){
  const p=probabilities[i], y=actual[i]
  squared+=(p-y)**2
  loss-=y?Math.log(p):Math.log1p(-p)
 }
 return {brier:squared/actual.length,logLoss:loss/actual.length}
}
const UNIFORM_BRIER=.24
const UNIFORM_LOSS=-(.6*Math.log(.6)+.4*Math.log(.4))
const VALIDATION_BLOCK_SIZE=100
function walkForwardReport(rows){
 if(!Array.isArray(rows))throw Error('Amostra cronológica inválida.')
 for(let i=0;i<rows.length;i++){
  const r=rows[i]
  if(!r||r.id!==51+i||typeof r.active!=='boolean'||!Number.isFinite(r.logEvidence)||[r.approx,r.conditional].some(m=>!m||!Number.isFinite(m.brier)||m.brier<0||m.brier>1||!Number.isFinite(m.logLoss)||m.logLoss<0))
   throw Error('Registro cronológico inválido na avaliação.')
 }
 const summarize=(block)=>{
  const n=block.length
  const summarizeModel=name=>{
   const brier=block.reduce((s,r)=>s+r[name].brier,0)/n
   const logLoss=block.reduce((s,r)=>s+r[name].logLoss,0)/n
   return {brier,logLoss,brierDelta:brier-UNIFORM_BRIER,logLossDelta:logLoss-UNIFORM_LOSS}
  }
  return {
   first:block[0].id,last:block[n-1].id,draws:n,complete:n===VALIDATION_BLOCK_SIZE,
   approximate:summarizeModel('approx'),conditional:summarizeModel('conditional'),
   logEvidence:block.reduce((s,r)=>s+r.logEvidence,0),
   selectorActiveDraws:block.filter(r=>r.active).length
  }
 }
 const windows=[]
 for(let i=0;i<rows.length;i+=VALIDATION_BLOCK_SIZE)windows.push(summarize(rows.slice(i,i+VALIDATION_BLOCK_SIZE)))
 const completed=windows.filter(w=>w.complete)
 const wins=model=>completed.filter(w=>w[model].brierDelta<-1e-12&&w[model].logLossDelta<-1e-12).length
 const total=rows.length?summarize(rows):null
 if(total)delete total.complete
 return {
  protocol:'lfv2-prequential-diagnostics-100',warmup:50,blockSize:VALIDATION_BLOCK_SIZE,
  uniform:{brier:UNIFORM_BRIER,logLoss:UNIFORM_LOSS},
  total,windows,completeWindows:completed.length,
  windowsBetterThanUniformOnBothScores:{approximate:wins('approximate'),conditional:wins('conditional')},
  status:'diagnostico_retrospectivo_sem_promocao',
  note:'Blocos consecutivos fixos desde o concurso 51, sem acesso aos resultados futuros e sem ajuste por bloco. As previsões usam treinamento sequencial compartilhado; os blocos não são observações independentes para inferência. A distribuição condicional avalia o modelo auxiliar de evidência, não os jogos. Resultados não certificam capacidade preditiva nem alteram o seletor.'
 }
}

const forecastNext=base=>evaluate(base,0,true)
return {evaluate,stats,names,overlap,coverageAudit,auditGroup,conditionalMarginals,marginalScores,walkForwardReport,forecastNext,validateHistory,jointEvidence:evidence}
})()

export {LFV2};
