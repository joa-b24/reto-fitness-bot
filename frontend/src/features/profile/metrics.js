import {offset} from '../nutrition/planner.js'
import {initialHabits} from '../lab/habitDefaults.js'

export const lanes={fisico:'Actividad',nutricion:'Nutrición',habitos:'Hábitos',descanso:'Descanso'}
export const health=[
  ['peso','Peso','kg'],['cintura','Cintura','cm'],['bodyFat','Grasa corporal','%'],['fatMass','Masa grasa','kg'],
  ['water','Agua corporal','%'],['bone','Masa ósea','kg'],['visceral','Grasa visceral',''],['age','Edad metabólica','años'],
  ['protein','Proteína corporal','%'],['score','Puntuación','pts'],
]
const builtins=[
  ['pasos','Pasos','pasos','fisico',10000],['ejercicio','Entrenamiento','min','fisico',30],
  ['sesiones','Sesiones','sesiones','fisico',1],['sesion_exterior','Al aire libre','','fisico',1],
  ['rpe','Intensidad','RPE','fisico',5],['agua','Agua','L','nutricion',2],
  ['alimentacion','Alimentación limpia','/ 10','nutricion',10],['comidas','Comidas','comidas','nutricion',5],
  ['sin_azucar','Sin azúcar refinada','','nutricion',1],['calorias','Calorías','kcal','nutricion',2000],
  ['proteina','Proteína','g','nutricion',90],['sueño','Sueño','h','descanso',8],
  ['calidad_sueño','Calidad del sueño','/ 10','descanso',8],['siesta','Siesta','min','descanso',30],
  ['mood','Mood del día','/ 5','descanso',4],['foto','Foto de progreso','','habitos',1],
]
export function dailyItems(settings) {
  const habits=settings.habits.length?settings.habits:initialHabits
  return [...builtins.map(([key,name,unit,lane,target])=>({key,name,unit,lane,target:settings.macros?.[key]?.[0]??target,builtin:true})),...habits]
    .map(item=>({lane:'habitos',direction:'+',points:0,...item,...settings.rules[item.key]}))
}

export const fmt=n=>n==null?'—':Number(n.toFixed(2)).toLocaleString('es-MX')
export const inRange=(date,r)=>date>=r.start && date<=r.end
export const avg=values=>values.length?values.reduce((n,v)=>n+v,0)/values.length:null
export const span=(start,end)=>Math.round((Date.parse(end)-Date.parse(start))/86400000)+1
export function periods(profile,windows) {
  const day=profile.today, month=day.slice(0,7)+'-01'
  const monday=offset(day,-((new Date(day).getUTCDay()+6)%7))
  const history=profile.days[0]?.day
  return [
    {label:'Semana actual',start:monday,end:offset(monday,6)},
    {label:'Mes actual',start:month,end:offset(offset(month,32).slice(0,7)+'-01',-1)},
    {label:'Últimos 30 días',start:offset(day,-29),end:day},
    ...windows.map(w=>({...w,label:w.label+' · '+w.start.slice(0,4)})),
    ...profile.phases.map(p=>({...p,label:'Fase · '+p.title})),
    {label:'Todo el historial',start:history || day,end:day,all:true},
  ]
}
export function dayValue(row,key) {
  const v=row.details.custom?.[key] ?? row.vals[key] ?? row.details.body?.[key]
  return Array.isArray(v)?v.length:typeof v==='number'?v:null
}
export function series(days,key) {
  return days.map(d=>({day:d.day,value:dayValue(d,key)})).filter(d=>d.value!=null)
}
export function dailyProgress(item,days) {
  const values=series(days,item.key).map(d=>d.value)
  const current=avg(values)
  const {target,direction}=item
  const pct=target ? (direction==='-'?2-current/target:current/target) : Number(direction==='+' || current===0)
  return {current,percentage:current==null?0:Math.max(0,Math.min(100,Math.round(pct*100))),count:values.length}
}
export function history(goal) {
  if (goal.kind==='steps') return goal.steps.filter(s=>s.done).sort((a,b)=>a.done.localeCompare(b.done))
    .map((s,i)=>({day:s.done,value:i+1,notes:s.label}))
  let current=goal.initial
  const dates=new Set()
  let period
  return goal.history.map(h=>{
    if (goal.kind==='cumulative') current+=h.value
    else if (goal.kind==='frequency') {
      const idx=Math.floor((span(goal.start,h.day)-1)/goal.days)
      if (idx!==period) dates.clear()
      period=idx
      dates.add(h.day)
      current=dates.size
    } else current=h.value
    return {...h,value:current}
  })
}
export function personalProgress(goal,range) {
  const entries=history(goal).filter(x=>inRange(x.day,range))
  const current=entries.at(-1)?.value
  const ratio=(current-goal.initial)/(goal.target-goal.initial)
  return {current,count:entries.length,percentage:current==null?0:Math.min(100,Math.max(0,Math.round(100*ratio)))}
}
export function streak(days,today) {
  let best=0,run=0,last
  for (const day of days) {
    if (!Object.keys(day.vals).length && !Object.keys(day.details.custom||{}).length) continue
    run=last && offset(last,1)===day.day?run+1:1
    last=day.day
    best=Math.max(run,best)
  }
  return {current:last && last>=offset(today,-1)?run:0,best}
}
