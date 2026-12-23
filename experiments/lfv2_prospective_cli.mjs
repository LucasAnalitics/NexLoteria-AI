#!/usr/bin/env node
import fs from 'node:fs'
import {randomUUID} from 'node:crypto'
import {createStudy,commitNext,resolveNext,report,auditStudy} from './lfv2_prospective.mjs'

function readHistory(file){
 const raw=fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'').trim()
 if(raw.startsWith('[')||raw.startsWith('{')){
  const value=JSON.parse(raw)
  return Array.isArray(value)?value:value.rows
 }
 const [header,...lines]=raw.split(/\r?\n/)
 if(header!=='modalidade,concurso,data,dezenas')throw Error('Use backup JSON da edição Windows ou CSV canônico modalidade,concurso,data,dezenas.')
 return lines.filter(Boolean).map(line=>{
  const parts=line.split(',')
  if(parts.length!==4||parts[0]!=='lotofacil'||!/^\d+$/.test(parts[1])||!/^\d{1,2}( \d{1,2}){14}$/.test(parts[3]))throw Error('Linha CSV inválida.')
  return [Number(parts[1]),parts[2],...parts[3].split(' ').map(Number)]
 })
}
const readStudy=file=>JSON.parse(fs.readFileSync(file,'utf8'))
function save(file,value,initial){
 const temporary=file+'.'+randomUUID()+'.tmp'
 try{
  fs.writeFileSync(temporary,JSON.stringify(value,null,2)+'\n',{flag:'wx',mode:0o600})
  if(initial){fs.linkSync(temporary,file);fs.unlinkSync(temporary)}
  else fs.renameSync(temporary,file)
 }finally{if(fs.existsSync(temporary))fs.unlinkSync(temporary)}
}
const [command,historyFile,studyFile,...unused]=process.argv.slice(2)
try{
 if(unused.length||!['start','prepare','resolve','report','audit'].includes(command)||!historyFile||(command==='report'?Boolean(studyFile):!studyFile))
  throw Error('Uso: start|prepare|resolve|audit HISTORICO.json ESTUDO.json; report ESTUDO.json')
 if(command==='report')console.log(JSON.stringify(report(readStudy(historyFile)),null,2))
 else if(command==='audit')console.log(JSON.stringify(await auditStudy(readStudy(studyFile),readHistory(historyFile)),null,2))
 else{
  const lock=studyFile+'.lock',fd=fs.openSync(lock,'wx',0o600)
  try{
   const history=readHistory(historyFile),now=new Date().toISOString()
   let study
   if(command==='start')study=await commitNext(createStudy(history,now),history,now)
   else if(command==='prepare')study=await commitNext(readStudy(studyFile),history,now)
   else study=resolveNext(readStudy(studyFile),history,now)
   save(studyFile,study,command==='start')
   console.log(JSON.stringify(report(study),null,2))
  }finally{fs.closeSync(fd);fs.unlinkSync(lock)}
 }
}catch(error){console.error(error.message);process.exitCode=1}
