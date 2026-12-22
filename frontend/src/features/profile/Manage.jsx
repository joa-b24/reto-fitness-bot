import {useState} from 'react'
import useSWR,{mutate} from 'swr'
import {api,fetcher} from '../../lib/api'
import {Card,CardHeader} from '../../components/ui/Card'
import {localDay} from '../lab/drafts'
import s from '../lab/Laboratory.module.css'
import ui from './Profile.module.css'

function useOptions(user,section,load=true) {
  const url='/api/options/'+section
  const {data,error,mutate:reload}=useSWR(load?url+'?user='+user:null,fetcher)
  const [status,setStatus]=useState('')
  const [busy,setBusy]=useState(false)
  async function save(payload){
    setBusy(true)
    try {
      const result=await api.post(url,{...payload,user})
      if(load) await reload(result,false)
      await mutate(k=>typeof k==='string' && /^\/api\/(profile|competition|training|hard75|logros-usuario|retos)\?/.test(k))
      setStatus('Cambios guardados')
      return true
    } catch {setStatus('No se guardó. Revisa los datos y actualiza si cambiaron.')}
    finally {setBusy(false)}
  }
  return {data,busy,save,note:<small role="status">{error?'No se pudo cargar la configuración.':busy?'Guardando…':status}</small>}
}

export function HardOptions({user,hard}){
  const {save,note,busy}=useOptions(user,'hard75',false)
  return <form className={s.page+' '+ui.editor} onSubmit={e=>{
    e.preventDefault()
    const values=Object.fromEntries(new FormData(e.currentTarget))
    save({start:values.start,active:!hard.active,calorias:Number(values.calorias),proteina:Number(values.proteina)})
  }}>
    <div key={hard.config?String(hard.active):"loading"} className={s.row}><label>Inicio de 75 Hard
      <input key={hard.config?.inicio || "new"} type="date" name="start" required readOnly={hard.active} defaultValue={hard.config?.inicio || localDay()}/>
    </label>
    {!hard.active && <>
      <label>Máximo diario · kcal<input name="calorias" type="number" defaultValue={hard.config?.calorias} required min="0.01" step="any"/></label>
      <label>Proteína mínima · g<input name="proteina" type="number" defaultValue={hard.config?.proteina} required min="0.01" step="any"/></label>
    </>}
    <button className={s.primary} disabled={busy || !hard.config}>{hard.active?'Desactivar reto':'Activar 75 Hard'}</button></div>
    {note}
  </form>
}

export function PlanChoice({user,onSelect}){
  const {data,save,busy,note}=useOptions(user,'timeline')
  return <div className={s.stack}>
    <div className={s.row}>
      <label>Plan activo en Inicio y Timeline
        <select disabled={busy || !data?.plans.length} value={data?.active||''} onChange={async e=>{
          const id=e.target.value
          if(await save({id})) onSelect(data.plans.find(p=>p.id===id)?.start)
        }}>
          {!data?.plans.length && <option value="">Sin plan</option>}
          {data?.plans.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </label>
      <details><summary>Nuevo plan</summary>
        <div className={s.row}><input maxLength={100} aria-label="Nombre del plan" placeholder="Nombre del plan"/>
          <button type="button" disabled={busy} onClick={async e=>{
            const field=e.currentTarget.previousElementSibling
            if(field.value.trim() && await save({action:'create',name:field.value})){field.value='';onSelect()}
          }}>Crear y usar</button></div>
      </details>
    </div>{note}
  </div>
}

const kinds={achievement:'Logros',mini:'Mini-retos',weekly:'Semanales',reward:'Premios',consequence:'Castigos'}
const weekdays=['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']
export function Administration({user}){
  const {data,save,note,busy}=useOptions(user,'admin')
  const [kind,setKind]=useState('achievement')
  const [id,setId]=useState('')
  const items=data?.items.filter(i=>i.kind===kind)||[]
  const item=items.find(i=>i.id===id)||items[0]
  return <div className={s.stack}>
    <Card><CardHeader title="Catálogo" subtitle="Los puntos ya registrados se conservan."/>
      <div className={ui.pair}>
        <label>Grupo<select value={kind} onChange={e=>{setId('');setKind(e.target.value)}}>
          {Object.entries(kinds).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
        <label>Elemento<select value={item?.id||''} onChange={e=>setId(e.target.value)}>
          {items.map(i=><option key={i.id} value={i.id}>{i.title}</option>)}</select></label>
      </div>
      {item && <form className={s.stack} key={kind+item.id+item.version} onSubmit={e=>{
        e.preventDefault()
        const f=Object.fromEntries(new FormData(e.currentTarget))
        save({...item,...f,points:Number(f.points)})
      }}>
        <label>Nombre<input name="title" defaultValue={item.title} maxLength={200} required/></label>
        {item.points!=null && <div className={ui.pair}>
          <label>Descripción<textarea name="description" defaultValue={item.description||''} maxLength={1000}/></label>
          <label>Puntos<input name="points" type="number" min="0" max="10000" step=".01" required defaultValue={item.points}/></label>
        </div>}
        <button disabled={busy} className={s.primary}>Guardar cambios</button>
      </form>}
      {note}
    </Card>
    <Card><CardHeader title="Publicaciones de Discord" subtitle="Hora de Ciudad de México · Una ronda por tipo y día"/>
      {data?.jobs.map(j=><form className={ui.job} key={j.kind+j.version} onSubmit={e=>{
        e.preventDefault()
        const f=Object.fromEntries(new FormData(e.currentTarget))
        save({...j,action:'schedule',weekday:f.day===''?null:Number(f.day),hour:f.hour,enabled:!!f.enabled})
      }}>
        <label className={ui.check}><input type="checkbox" name="enabled" defaultChecked={j.enabled}/>{kinds[j.kind]||'Bingo'}</label>
        <select name="day" aria-label="Frecuencia" defaultValue={j.weekday??''}><option value="">Todos los días</option>
          {weekdays.map((d,i)=><option key={d} value={i}>{d}</option>)}</select>
        <input name="hour" aria-label="Hora" required type="time" defaultValue={j.hour}/>
        <button disabled={busy}>Guardar</button>
      </form>)}
      {note}
    </Card>
  </div>
}
