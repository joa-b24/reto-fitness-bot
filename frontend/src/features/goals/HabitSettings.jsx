import {useState} from 'react'
import useSWR, {mutate} from 'swr'
import {Card,CardHeader} from '../../components/ui/Card'
import {Icon} from '../../components/ui/Icon'
import {api,fetcher} from '../../lib/api'
import {drafts} from '../lab/drafts'
import {dailyItems,fmt,lanes} from '../profile/metrics'
import {ProgressRows} from './ProgressRows'
import {initialHabits} from '../lab/habitDefaults'
import limits from '../../config/recordLimits.json'
import s from '../lab/Laboratory.module.css'
import ui from './Goals.module.css'

const blank={name:'',unit:'veces',category:'Personal',target:1,direction:'+',style:'number',icon:'pill',options:[]}
const icons={headphones:'Audífonos','book-open':'Libro','phone-off':'Celular',star:'Estrella',shower:'Ducha',pill:'Suplementos',heart:'Corazón',sun:'Sol',brain:'Mente'}

export function HabitSettings({user,profile,range,onScreen,filter}) {
  const {data,error,mutate:refresh} = useSWR('/api/habit-settings?user='+user,fetcher)
  const diaryPrefix='/api/diary?user='+user+'&'
  const hasDraft=[...drafts.keys()].some(key=>key.startsWith(diaryPrefix))
  const [busy,setBusy]=useState(false)
  const [manage,setManage]=useState(false)
  const [points,setPoints]=useState(0)
  const [style,setStyle]=useState('number')
  const [editing,setEditing]=useState(null)
  const [message,setMessage]=useState('')
  if (error) return <p role="alert">No pudimos cargar tus hábitos.</p>
  if (!data) return <div className={s.skeleton} aria-label="Cargando hábitos" role="status"/>
  const list=data.habits.length?data.habits:initialHabits
  const all=dailyItems(data)
  const active=all.filter(h=>!h.archived)
  const total=active.reduce((sum,h)=>sum+Math.round(100*h.points),0)
  const projected=(total-Math.round(100*(editing?.archived?0:editing?.points||0))+Math.round(100*Number(points)))/100
  const shown=all.filter(h=>filter==='archived'?h.archived:!h.archived)
  function open(item) {
    if (hasDraft && item.key) {
      setMessage('Guarda o descarta el registro para modificar hábitos existentes.')
      return
    }
    setPoints(item.archived?0:item.points||0)
    setMessage('')
    setStyle(item.style)
    setEditing(item)
  }
  async function submit(e) {
    e.preventDefault()
    const data=Object.fromEntries(new FormData(e.currentTarget))
    if (projected>100 || projected<0) return
    if (editing.builtin) {
      return persist(list,{key:editing.key,direction:data.direction,target:Number(data.target),points:Number(points)})
    }
    if (!data.name.trim() || !data.unit.trim() || !data.category.trim()) {
      setMessage('Completa el nombre, la unidad y la categoría.');return
    }
    const item={...data,points:Number(points),name:data.name.trim(),unit:data.unit.trim(),category:data.category.trim(),target:Number(data.target), key:editing.key || 'custom-'+crypto.randomUUID(),
      options:data.style==='multi'?data.options.split(',').map(x=>x.trim()).filter(Boolean):[]}
    if (item.style==='multi' && (!item.options.length || item.options.length!==new Set(item.options).size)){
      setMessage('Escribe opciones distintas separadas por comas.');return
    }
    const rule=limits[item.key]
    if (item.style==='multi' && (item.target>item.options.length || item.options.length>Math.min(30,rule?.max??30))) {
      setMessage('Revisa la meta y la cantidad de opciones del hábito.');return
    }
    if (item.style==='buttons' && (!Number.isInteger(item.target) || item.target>29)) {
      setMessage('Los botones admiten metas enteras de 0 a 29.');return
    }
    if (busy || (editing.key && hasDraft)) return
    return persist(editing.key?list.map(h=>h.key===item.key?item:h):[...list,item])
  }
  async function persist(habits,rule) {
    if (busy) return
    setBusy(true)
    try {
      await api.post('/api/habit-settings',{user,habits,rule,revision:data.revision})
      await refresh()
      await mutate(k=>typeof k==='string' && k.startsWith(diaryPrefix),
        snapshot=>snapshot && {...snapshot,habits}, {revalidate:false})
      await mutate(k=>typeof k==='string' && /^[/]api[/](profile|competition|points|latest|ranking|kpi|diary)/.test(k))
      setPoints(0)
      setEditing(null)
      setManage(false)
      setMessage('Meta diaria guardada.')
    } catch (err) {
      if (err.message.startsWith('409')) {
        await refresh()
        setEditing(null)
        setMessage('La configuración cambió. Vuelve a abrir la meta.')
      } else setMessage('No se pudo guardar. Revisa los campos y el límite diario de puntos.')
    }
    finally {setBusy(false)}
  }
  if (filter==='personal') return null
  return <section className={s.stack} aria-label="Hábitos de Registro">
    <div className={s.toolbar}>
      <strong>{filter==='archived'?'Hábitos archivados':'Metas diarias'}</strong>
      <div className={ui.manage}>
        <button type="button" disabled={busy} onClick={()=>{setManage(false);open(blank)}}>+ Nuevo hábito</button>
        <button type="button" disabled={busy} aria-expanded={manage} onClick={()=>{setManage(!manage);setEditing(null);setMessage('')}}>
          <Icon name="settings" size={14}/>Configurar hábitos
        </button>
      </div>
    </div>
    {filter!=='archived' && <div className={ui.budget}>
      <div><strong>{fmt(total/100)} / 100 pts</strong><span>Máximo diario</span></div>
      <div className={ui.bands}>{Object.keys(lanes).map(lane=>
        <span key={lane} style={{background:'var(--lane-'+lane+')',width:active.filter(h=>h.lane===lane).reduce((n,h)=>n+h.points,0)+'%'}}/>)}</div>
      <div>{Object.entries(lanes).map(([key,name])=><small key={key} style={{color:'var(--lane-'+key+')'}}>{name} · {fmt(active.filter(h=>h.lane===key).reduce((n,h)=>n+h.points,0))}</small>)}</div>
      {total<10000 && <small className={ui.warn}>Quedan {fmt(100-total/100)} puntos sin asignar. Puedes guardar así.</small>}
    </div>}
    {!editing && message && <small role="status">{message}</small>}
    {manage && <div className={s.row}>
      {hasDraft ? <small>Guarda o descarta el registro para modificar hábitos existentes.</small> :
        active.map(h=><button type="button" key={h.key} disabled={busy} onClick={()=>open(h)}>{h.name}</button>)}
    </div>}
    {editing && <Card accent="var(--lane-habitos)">
      <CardHeader title={editing.key?editing.name:'Nuevo hábito'} subtitle="Los cambios se aplican desde hoy. Las fechas anteriores conservan sus puntos."/>
      <form key={editing.key || 'new'} className={s.grid} onSubmit={submit}>
        {[['name','Nombre'],['unit','Unidad'],['category','Categoría'],['target','Meta']].filter(([k])=>!editing.builtin || k==='target').map(([k,title])=>
          <label key={k}>{title}<input required type={k==='target'?'number':'text'} min="0" step="any" maxLength="50" name={k} defaultValue={editing[k]}/></label>)}
        {[['icon','Ícono',icons],['direction','Dirección',{'+':'Más es mejor','-':'Menos es mejor'}],
          ['style','Control',{number:'Número',slider:'Barra',buttons:'Botones',multi:'Selección múltiple'}]].filter(([key])=>!editing.builtin || key==='direction').map(([key,title,map])=>
          <label key={key}>{title}<select name={key} defaultValue={editing[key]} onChange={key==='style'?e=>setStyle(e.target.value):undefined}>
            {Object.entries(map).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>)}
        {style==='multi' && <label>Opciones separadas por comas<input required name="options" placeholder="Creatina, B12, …" defaultValue={editing.options.join(', ')}/></label>}
        <label>Puntos diarios
          <input type="number" name="points" min="0" max="100" step="0.01" required value={points} onChange={e=>setPoints(e.target.value)}/>
          <small>0 para seguimiento sin puntos</small>
        </label>
        <div className={ui.budgetNotice}>
          <strong>{fmt(projected)} / 100 pts</strong>
          {projected>100 ? <small role="alert">Excedes el máximo diario por {fmt(projected-100)} pts.</small> :
            projected<100 && <small className={ui.warn}>Quedan {fmt(100-projected)} puntos disponibles. Puedes guardar así.</small>}
        </div>
        <button className={s.primary} disabled={busy || projected>100 || (!!editing.key && hasDraft)}>Guardar hábito</button>
        <button type="button" disabled={busy} onClick={()=>{setEditing(null);setMessage('')}}>Cancelar</button>
      </form>
      {editing.key && !editing.builtin && !editing.archived && <button className={ui.archive} disabled={busy} type="button"
        onClick={()=>{if(confirm('¿Quitar la meta de Registro y conservar su historial?')) persist(list.map(h=>h.key===editing.key?{...h,archived:true,points:0}:h))}}>Archivar hábito</button>}
      {message && <p role="alert">{message}</p>}
    </Card>}
    <ProgressRows daily={shown} personal={[]} {...{profile,range,onScreen}} edit={item=>{
      open(item)
      if (!hasDraft) requestAnimationFrame(()=>document.querySelector('[aria-label="Hábitos de Registro"] form')?.scrollIntoView({block:'center'}))
    }}/>
  </section>
}
