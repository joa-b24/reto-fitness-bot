import {offset} from '../nutrition/planner.js'

// Las entradas proceden del historial ordenado de una sola métrica por fecha.
export function rollingWeek(rows) {
  let first=0,total=0
  return rows.map(({day,value},i)=>{
    total+=value
    const start=offset(day,-6)
    while (rows[first].day<start) total-=rows[first++].value
    return {day,value:Number((total/(i-first+1)).toFixed(2))}
  })
}

export function compareLabs(days) {
  const previous=new Map()
  return days.flatMap(({day,details})=>(details.labs||[]).map(test=>{
    const key=JSON.stringify([test.name.trim().toLowerCase(),test.unit.trim()])
    const prior=previous.get(key)
    previous.set(key,{day,value:test.value})
    return {...test,day,prior:prior?.day<day?prior:undefined}
  }))
}

export function nextDayActivity(sleep,activity) {
  const byDate=new Map(activity.map(row=>[row.day,row.value]))
  return sleep.flatMap(({day,value})=>{
    const next=offset(day,1)
    return byDate.has(next)?[{day:next,sleep:value,minutes:byDate.get(next)}]:[]
  })
}
