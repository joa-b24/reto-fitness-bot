import {useState} from 'react'
import useSWR from 'swr'
import {fetcher} from '../../lib/api'
import {periods} from './metrics'
import styles from './Profile.module.css'

export function Period({profile,windows,range,onChange}) {
  const [custom,setCustom]=useState(range.label==='Personalizado')
  const options=periods(profile,windows)
  const index=options.findIndex(r=>r.label===range.label && r.start===range.start)
  return <div className={styles.period}>
    <select value={custom?-1:index} aria-label="Periodo o fase" onChange={e=>{
      const next=Number(e.target.value)
      setCustom(next===-1)
      onChange(next===-1?{label:'Personalizado',start:range.start,end:range.end}:options[next])
    }}>
      {options.map((r,i)=><option key={i} value={i}>{r.label}</option>)}
      <option value={-1}>Personalizado</option>
    </select>
    {custom ? <>
      <input type="date" aria-label="Desde" value={range.start} max={range.end}
        onChange={e=>{if (e.target.value && e.target.validity.valid) onChange({...range,start:e.target.value})}}/>
      <input type="date" aria-label="Hasta" value={range.end} min={range.start}
        onChange={e=>{if (e.target.value && e.target.validity.valid) onChange({...range,end:e.target.value})}}/>
    </> : <small>{range.start} — {range.end}</small>}
  </div>
}

export function WithProgress({user,children}) {
  const profile=useSWR('/api/profile?user='+user,fetcher,{revalidateOnMount:true})
  const competition=useSWR('/api/competition?user='+user,fetcher)
  const settings=useSWR('/api/habit-settings?user='+user,fetcher)
  const goals=useSWR('/api/goals?user='+user,fetcher)
  const sources=[profile,competition,settings,goals]
  if (sources.some(s=>s.error)) return <p role="alert">No se pudo cargar el progreso. <button onClick={()=>sources.forEach(s=>s.mutate())}>Reintentar</button></p>
  if (sources.some(s=>!s.data)) return <p role="status">Cargando progreso…</p>
  return children({profile:profile.data,windows:competition.data.windows,reviews:competition.data.reviews,settings:settings.data,goals:goals.data.goals,
    refresh:profile.mutate})
}
