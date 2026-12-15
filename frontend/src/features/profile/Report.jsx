import {useState} from 'react'
import {avg,fmt,inRange,series} from './metrics'
import ui from './Profile.module.css'
import s from '../lab/Laboratory.module.css'

export function Report({profile,settings,days,items,range}){
  const [checked,setChecked]=useState([])
  const options=[
    {key:'points',title:'Puntos',text:fmt(profile.events.filter(e=>inRange(e.day,range)).reduce((n,e)=>n+e.points,0))+' pts'},
    ...items.filter(item=>settings.metrics.includes(item.key)).map(item=>{
      const values=series(days,item.key)
      return {key:item.key,title:item.name,text:values.length?
        fmt(avg(values.map(r=>r.value)))+' '+item.unit+' · promedio de '+values.length+' días':'Sin datos'}
    })
  ]
  const lines=options.filter(x=>checked.includes(x.key)).map(x=>x.title+' · '+x.text)
  const preview=['FitQuest · '+range.start+' — '+range.end,...lines].join('\n')
  function download(){
    const url=URL.createObjectURL(new Blob([preview],{type:'text/plain;charset=utf-8'}))
    const link=document.createElement('a')
    link.download='fitquest-'+range.end+'.txt'
    link.href=url
    link.click()
    setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
  return <details className={ui.report}>
    <summary>Preparar reporte</summary>
    <p>Elige los datos que quieres incluir. El archivo se guarda en tu dispositivo.</p>
    <div className={s.row}>{options.map(x=><label className={ui.check} key={x.key}>
      <input type="checkbox" checked={checked.includes(x.key)} onChange={e=>setChecked(e.target.checked?
        [...checked,x.key]:checked.filter(k=>k!==x.key))}/>{x.title}
    </label>)}</div>
    <pre>{preview}</pre>
    <button type="button" disabled={!lines.length} onClick={download}>Descargar reporte</button>
  </details>
}
