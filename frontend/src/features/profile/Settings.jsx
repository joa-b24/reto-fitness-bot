import {useState} from 'react'
import useSWR,{mutate as refreshKey} from 'swr'
import {api,fetcher} from '../../lib/api'
import {Card,CardHeader} from '../../components/ui/Card'
import {Icon} from '../../components/ui/Icon'
import {Targets} from '../nutrition/Nutrition'
import s from '../lab/Laboratory.module.css'
import ui from './Profile.module.css'

function DiscordSettings({user}) {
  const {data,mutate,error}=useSWR('/api/discord?user='+user,fetcher,{shouldRetryOnError:false})
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  if (!data?.available || error) return null
  async function send(action,code) {
    if (busy) return
    setBusy(true)
    try {
      const result=await api.post('/api/discord',{user,action,code})
      await mutate(result,false)
      setMessage(action==='link'?'Cuenta vinculada. Activa los avisos si quieres recibirlos.':'Preferencias actualizadas.')
    } catch {setMessage('No se pudo confirmar el cambio. Comprueba la cuenta y la vigencia del código.')}
    finally {setBusy(false)}
  }
  return <Card>
    <CardHeader title="Discord" subtitle={data.linked?'Cuenta vinculada':'Vincula tu cuenta por mensaje privado'}/>
    {data.linked ? <div className={s.row}>
      <button className={s.primary} disabled={busy} onClick={()=>send(data.enabled?'disable':'enable')}>
        {data.enabled?'Pausar avisos privados':'Activar avisos privados'}</button>
      <button className={s.bare} disabled={busy} onClick={()=>send('unlink')}>Desvincular</button>
    </div> : <form className={s.stack} onSubmit={e=>{
      e.preventDefault()
      const field=e.currentTarget.elements.code
      send('link',field.value)
      field.value=''
    }}>
      <p>Envía <strong>!vincular</strong> al bot por privado. El código dura cinco minutos.</p>
      <label>Código de Discord
        <input name="code" autoComplete="off" type="password" maxLength={100} required placeholder="Código de un solo uso"/>
      </label>
      <button className={s.primary} disabled={busy}>Vincular Discord</button>
    </form>}
    {message && <p role="status">{message}</p>}
  </Card>
}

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
      aria-label={(key==='metrics'?'Indicador ':'Destacar ')+item.name}
      onClick={()=>change(key,on?current.filter(k=>k!==item.key):[...current,item.key])}>{on?'✓':'+'}</button>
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
        <div className={ui.choices}>
          <div><strong>Indicador</strong><strong>Resumen</strong><strong>Destacar</strong></div>
          {items.filter(i=>!i.archived && (!i.id || i.state==='active')).map(i=><div key={i.key}>
            <span>{i.name}</span>
            {i.id?<span/>:choose('metrics',i)}
            {choose('pins',i)}
          </div>)}
        </div>
      </Card>
      <Card><CardHeader title="Privacidad y recordatorios" subtitle="Salud es privada. La visibilidad de cada meta se elige en Metas."/>
        {[['private','Ocultar Salud hasta pulsar Mostrar'],['training','Recordatorios de entrenamientos'],['meals','Recordatorios de comidas']].map(([k,title])=>
          <label className={ui.toggle} key={k}><input type="checkbox" checked={draft[k]} onChange={e=>change(k,e.target.checked)}/>{title}</label>)}
        <p className={import.meta.env.MODE === 'fitquest' ? undefined : 'lab-note'}>Los avisos requieren vincular Discord, activar los mensajes privados y tener el bot conectado.</p>
        <button type="button" onClick={()=>onScreen('mas','metas')}>Gestionar privacidad de metas</button>
      </Card>
      <button className={s.primary} disabled={busy || !draft.alias.trim()}>Guardar preferencias</button>
    </form>
    {message && <p role="status">{message}</p>}
    <DiscordSettings user={user}/>
    <Card><CardHeader title="Objetivos nutricionales" subtitle="Se aplican también en Plan → Nutrición."/>
      {data?<Targets data={data} save={macros}/>:<small>{error?'No se pudieron leer tus objetivos.':'Cargando…'}</small>}
    </Card>
  </>
}
