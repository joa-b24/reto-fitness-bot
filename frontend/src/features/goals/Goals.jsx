import { useRef, useState } from 'react'
import useSWR from 'swr'
import { api, fetcher } from '../../lib/api'
import { Card, CardHeader } from '../../components/ui/Card'
import { Icon } from '../../components/ui/Icon'
import gStyles from './Goals.module.css'
import {ProgressRows} from './ProgressRows'
import {Period,WithProgress} from '../profile/Period'
import {periods} from '../profile/metrics'
import { HabitSettings } from './HabitSettings'
import { localDay } from '../lab/drafts'
import s from '../lab/Laboratory.module.css'

const types = {ascending:'Ascendente',descending:'Descendente',cumulative:'Acumulada',steps:'Etapas',frequency:'Frecuencia'}
const states = {active:'Activa',paused:'Pausada',completed:'Completada',archived:'Archivada'}

const examples = {
  ascending: ['trending-up','Subir mi ELO','ELO','El objetivo debe superar al valor inicial.'],
  descending: ['trending-down','Mejorar mi media de cubo','segundos','El objetivo debe ser menor que el valor inicial.'],
  cumulative: ['plus','Terminar mi libro','páginas','Se suman los avances al valor inicial.'],
  steps: ['milestone','Completar el curso','módulos','Cada etapa marcada suma una unidad.'],
  frequency: ['calendar','Practicar ajedrez','días','Cuenta los días con actividad dentro de cada periodo.'],
}

function GoalForm({save,goal,onClose}) {
  const [kind,setKind] = useState(goal?.kind || 'ascending')
  async function submit(e) {
    e.preventDefault()
    const fields = Object.fromEntries(new FormData(e.currentTarget))
    if (await save({...fields,kind,id:goal?.id, action:goal?'edit':'create',initial:Number(fields.initial||0),
      target:Number(fields.target||goal?.target||0),days:Number(fields.days||0),
      steps:(fields.steps||'').split('\n').map(x=>x.trim()).filter(Boolean)})) onClose()
  }
  const [,example,unit,helper]=examples[kind]
  return <Card accent="var(--accent)" className={gStyles.panel}>
    <CardHeader title={goal?'Editar meta':'Nueva meta'}
      subtitle={goal?types[kind]:'¿Cómo quieres medir tu avance?'}
      action={<span className={gStyles.privacy}><Icon name={goal?.shared?'unlock':'lock'} size={13}/>{goal?.shared?'Compartida':'Privada'}</span>}/>
    <form onSubmit={submit} className={gStyles.form}>
      <small>Seguimiento personal sin puntos. Para registrar a diario, crea un hábito en Diarias.</small>
      {!goal && <div role="group" aria-label="Tipo de meta" className={gStyles.kinds}>
        {Object.entries(types).map(([id,name])=>
          <button key={id} type="button" aria-pressed={kind===id} onClick={()=>setKind(id)}>
            <Icon name={examples[id][0]} size={17}/>{name}
          </button>)}
      </div>}
      <div className={gStyles.fields}>
        <label>Nombre de la meta<input name="name" required maxLength={200} placeholder={example} defaultValue={goal?.name}/></label>
        <label>Unidad<input name="unit" maxLength={200} placeholder={unit} defaultValue={goal?.unit}/></label>
        {!goal && <label>Grupo opcional<input name="group" maxLength={200} placeholder="Ej. Aprendizaje"/></label>}
      </div>
      {!goal && <section className={gStyles.metric} key={kind}>
        <div className={gStyles.heading}><Icon name="target" size={17}/>Objetivo</div>
        <small>{helper}</small>
        {kind==='steps' ? <label>Una etapa por línea<textarea name="steps" required rows={4} placeholder={'Introducción\nPráctica\nProyecto final'}/></label> :
          <div className={gStyles.range}>
            {kind==='frequency' ? <label>Días con actividad<input name="target" type="number" min="1" max="365" required placeholder="3"/></label> :
              <label>Valor inicial<input name="initial" type="number" step="any" min={kind==='cumulative'?0:undefined} required defaultValue="0"/></label>}
            <Icon name="arrow-right" size={16}/>
            {kind==='frequency' ? <label>Periodo en días<input name="days" type="number" min="1" max="365" defaultValue="7" required/></label> :
              <label>Valor objetivo<input name="target" type="number" required step="any" placeholder={kind==='descending'?'15':'100'}/></label>}
          </div>}
      </section>}
      <div className={gStyles.fields}>
        {!goal && <label>Inicio<input name="start" type="date" required defaultValue={localDay()}/></label>}
        {goal && !['steps','frequency'].includes(kind) && <label>Valor objetivo<input name="target" type="number" step="any" required defaultValue={goal.target}/></label>}
        <label>Fecha límite opcional<input type="date" name="deadline" min={goal?.start} defaultValue={goal?.deadline || ''}/></label>
      </div>
      <div className={gStyles.actions}>
        <button type="button" onClick={onClose}>Cancelar</button>
        <button className={s.primary}><Icon name="check-circle" size={16}/>Guardar meta</button>
      </div>
    </form>
  </Card>
}

function Goal({goal:g,save,challenges}) {
  const [editing,setEditing] = useState(false)
  const [day,setDay] = useState(localDay)
  const update = data => save({id:g.id,...data})
  const pending = useRef(null)
  async function measure(e) {
    e.preventDefault()
    const form = e.currentTarget
    const fd = new FormData(form)
    const changes = {action:'measure',day,value:Number(fd.get('value')),notes:fd.get('notes')}
    const signature = JSON.stringify(changes)
    if (pending.current?.signature!==signature) pending.current={signature,id:crypto.randomUUID()}
    if (await update({...changes,entry:pending.current.id})) {
      pending.current=null
      if (form.elements.value) form.elements.value.value=''
      form.elements.notes.value=''
    }
  }
  if (editing) return <GoalForm goal={g} save={save} onClose={()=>setEditing(false)}/>
  return <article className={s.goal}>
    <div className={s.item}>
      <strong>{g.name}</strong><span>{g.current} / {g.target} {g.unit}</span>
      <small>{types[g.kind]} · {g.percentage}% · {g.shared?'Compartida':'Privada'}</small>
    </div>
    <progress aria-label={g.name} max={100} value={g.percentage}/>
    <small>Desde {g.start}{g.deadline?' · Hasta '+g.deadline:''}{g.days?' · Cada '+g.days+' días':''}</small>
    {g.state==='active' && <form className={s.row} onSubmit={measure}>
      <label>Fecha<input value={day} onChange={e=>setDay(e.target.value)} type="date" min={g.start} max={localDay()} required/></label>
      {g.kind==='steps' ? g.steps.map(x=>
        <button key={x.position} type="button" aria-pressed={!!x.done} title={x.done||''}
          onClick={()=>update({action:'measure',position:x.position,done:!x.done,day})}>{x.done?'✓ ':''}{x.label}</button>) :
        <>
          {g.kind!=='frequency' && <label>{g.kind==='cumulative'?'Cantidad a añadir':'Medición'}
            <input type="number" name="value" step="any" required/></label>}
          <label>Nota opcional<input name="notes" maxLength={200}/></label>
          <button className={s.primary}>{g.kind==='frequency'?'Marcar día':'Registrar avance'}</button>
        </>}
    </form>}
    <details>
      <summary>Historial y configuración</summary>
      <div className={s.stack}>
        {g.steps.filter(x=>x.done).map(x=><span key={x.position}>{x.done} · {x.label}</span>)}
        {[...g.history].reverse().map((entry,i)=><span key={i}>{entry.day} · {entry.value} {g.unit} {entry.notes}</span>)}
        <div className={s.row}>
          <button onClick={()=>setEditing(true)}>Editar</button>
          <button onClick={()=>update({action:'share',shared:!g.shared})}>{g.shared?'Hacer privada':'Compartir nombre y objetivo'}</button>
          <select className={s.select} aria-label="Estado" value={g.state} onChange={e=>update({action:'state',state:e.target.value})}>
            {Object.entries(states).map(([key,name])=><option key={key} value={key}>{name}</option>)}
          </select>
        </div>
        <small>Vincular un reto es opcional. El avance no concede puntos.</small>
        <div className={s.row}>{challenges.map(challenge=>
          <button key={challenge.id} aria-pressed={g.links.includes(challenge.id)}
            onClick={()=>update({action:'link',instance:challenge.id,enabled:!g.links.includes(challenge.id)})}>
            {challenge.nombre}
          </button>)}</div>
      </div>
    </details>
  </article>
}

export function Goals({user,onScreen}) {
  return <WithProgress user={user}>{data=><GoalList user={user} onScreen={onScreen} {...data}/>}</WithProgress>
}

function GoalList({user,onScreen,profile,windows}) {
  const [range,setRange]=useState(()=>periods(profile,windows)[2])
  const [filter,setFilter]=useState('all')
  const [expanded,setExpanded]=useState(null)
  const {data,error,mutate} = useSWR('/api/goals?user='+user,fetcher)
  const {data:challenges} = useSWR('/api/retos?user='+user,fetcher)
  const [creating,setCreating] = useState(false)
  const [habit,setHabit]=useState(false)
  const [busy,setBusy] = useState(false)
  const [message,setMessage] = useState('')
  async function save(body) {
    if (busy) return false
    setBusy(true)
    try {
      const response=await api.post('/api/goals',{...body,user})
      if (body.action==='create') {
        const created=response.goals.find(g=>!data.goals.some(prev=>prev.id===g.id))
        setExpanded(created?.id)
      }
      await mutate(response,false)
      setMessage('Cambios guardados')
      return true
    } catch {
      setMessage('No se guardó. Revisa fecha, dirección y valores de la meta.')
      return false
    } finally { setBusy(false) }
  }
  if (error) return <p role="alert">No se pudieron cargar tus metas.</p>
  if (!data) return <div className={s.skeleton} role="status" aria-label="Cargando metas"/>
  const personal=data.goals.filter(g=>filter==='archived'?g.state==='archived':g.state!=='archived')
  const groups = [...new Set(personal.map(g=>g.group_name))]
  const selected=personal.find(g=>g.id===expanded)
  return <div className={s.page}>
    <div className={s.toolbar}>
      <div className={gStyles.filters}>
        {Object.entries({all:'Todas',daily:'Diarias',personal:'Personales',archived:'Archivadas'}).map(([id,title])=>
          <button type="button" key={id} aria-pressed={filter===id} onClick={()=>{setFilter(id);setExpanded(null);setCreating(false);setHabit(false)}}>{title}</button>)}
      </div>
      {!creating && !habit && <div className={s.row}>
        <button onClick={()=>{setExpanded(null);setHabit(true);setFilter('daily')}}>+ Nuevo hábito</button>
        <button className={s.primary} onClick={()=>{setMessage('');setExpanded(null);setCreating(true);setFilter('personal')}}>+ Nueva meta</button>
      </div>}
      <Period {...{profile,windows,range}} onChange={setRange}/>
    </div>
    <HabitSettings key={habit?'new':filter} creating={habit} onClose={()=>setHabit(false)} {...{user,profile,range,filter,onScreen}}/>
    {filter!=='daily' && <fieldset disabled={busy}>
      <div className={s.row}>
        <strong>Metas personales</strong>
        <small role="status">{message}</small>
      </div>
      {creating && <GoalForm save={save} onClose={()=>setCreating(false)}/>}
      {selected && <div className={s.stack}>
        <button className={gStyles.close} onClick={()=>setExpanded(null)}>Cerrar detalle</button>
        <Goal key={selected.id} goal={selected} save={save} challenges={challenges||[]}/>
      </div>}
      {groups.map(group=><section key={group||''} className={s.stack}>
        <strong>{group || 'Sin grupo'}</strong>
        <ProgressRows daily={[]} personal={personal.filter(g=>g.group_name===group)} {...{profile,range,onScreen}}
          expand={id=>{setExpanded(id);setCreating(false);requestAnimationFrame(()=>document.querySelector('article')?.scrollIntoView({block:'center'}))}}/>
      </section>)}
      {data.shared.length>0 && <strong>Compartidas conmigo</strong>}
      {data.shared.map((g,i)=><p key={i}>{g.owner_name} · {g.title} · {g.target} {g.unit}</p>)}
    </fieldset>}
  </div>
}
