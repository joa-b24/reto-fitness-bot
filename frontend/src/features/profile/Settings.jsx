import {useState} from 'react'
import useSWR,{mutate as refreshKey} from 'swr'
import {api,fetcher} from '../../lib/api'
import {Card,CardHeader} from '../../components/ui/Card'
import {Icon} from '../../components/ui/Icon'
import {Targets} from '../nutrition/Nutrition'
import s from '../lab/Laboratory.module.css'
import ui from './Profile.module.css'

export function Settings({settings,profile,user,refresh,items,onScreen}) {
  const [draft,setDraft]=useState(settings)
  const [message,setMessage]=useState('')
  const [busy,setBusy]=useState(false)
  const {data,mutate,error}=useSWR('/api/nutrition?user='+user+'&day='+profile.today,fetcher)
  function change(key,value) {
    setDraft({...draft,[key]:value})
    setMessage('')
  }
  function choose(key,item) {
    const current=draft[key]
    const on=current.includes(item.key)
    return <button type="button" key={item.key} aria-pressed={on} disabled={!on && current.length>=4}
      onClick={()=>change(key,on?current.filter(k=>k!==item.key):[...current,item.key])}>{item.name}</button>
  }
  async function save(event) {
    event.preventDefault()
    setBusy(true)
    try {
      await refresh(await api.post('/api/profile',{user,settings:draft}),false)
      setMessage('Preferencias guardadas')
    } catch {setMessage('No se pudieron guardar las preferencias.')}
    finally {setBusy(false)}
  }
  async function macros(values) {
    try {
      await mutate(await api.post('/api/nutrition',{user,day:profile.today,...values}),false)
      await refreshKey('/api/habit-settings?user='+user)
      await refreshKey('/api/agenda?user='+user)
      setMessage('Objetivos nutricionales guardados')
    } catch {setMessage('Revisa los rangos de nutrición.')}
  }
  return <>
    <form className={s.stack} onSubmit={save}>
      <Card><CardHeader title="Mi perfil" subtitle={profile.timezone}/>
        <div className={ui.pair}>
          <label>Nombre en Perfil<input required maxLength={40} value={draft.alias} onChange={e=>change('alias',e.target.value)}/></label>
          <div className={s.row}>{['star','sun','flame','heart','trophy','moon'].map((icon,i)=>
            <button type="button" key={icon} aria-pressed={draft.avatar===icon} aria-label={['Estrella','Sol','Fuego','Corazón','Trofeo','Luna'][i]}
              onClick={()=>change('avatar',icon)}><Icon name={icon} size={18}/></button>)}</div>
        </div>
      </Card>
      <Card><CardHeader title="Personaliza el resumen" subtitle="Elige hasta cuatro indicadores y cuatro metas destacadas."/>
        <div className={s.row}>{items.filter(i=>!i.id && !i.archived).map(i=>choose('metrics',i))}</div>
        <h4>Metas destacadas</h4>
        <div className={s.row}>{items.filter(i=>!i.archived && (!i.id || i.state==='active')).map(i=>choose('pins',i))}</div>
      </Card>
      <Card><CardHeader title="Privacidad y recordatorios" subtitle="Salud es privada. La visibilidad de cada meta se elige en Metas."/>
        {[['private','Ocultar Salud hasta pulsar Mostrar'],['training','Recordatorios de entrenamientos'],['meals','Recordatorios de comidas']].map(([k,title])=>
          <label className={ui.check} key={k}><input type="checkbox" checked={draft[k]} onChange={e=>change(k,e.target.checked)}/>{title}</label>)}
        <p className="lab-note">Discord en ensayo. Se guardan las preferencias. La vinculación y los envíos reales están pendientes.</p>
        <button type="button" onClick={()=>onScreen('mas','metas')}>Gestionar privacidad de metas</button>
      </Card>
      <button className={s.primary} disabled={busy || !draft.alias.trim()}>Guardar preferencias</button>
    </form>
    {message && <p role="status">{message}</p>}
    <Card><CardHeader title="Objetivos nutricionales" subtitle="Se aplican también en Plan → Nutrición."/>
      {data?<Targets data={data} save={macros}/>:<small>{error?'No se pudieron leer tus objetivos.':'Cargando…'}</small>}
    </Card>
  </>
}
