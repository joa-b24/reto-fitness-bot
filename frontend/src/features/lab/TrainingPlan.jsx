import { useEffect, useRef, useState } from 'react'
import useSWR, { mutate } from 'swr'
import {PlanChoice} from '../profile/Manage'
import { Card, CardHeader } from '../../components/ui/Card'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { Icon } from '../../components/ui/Icon'
import { SliderInput } from '../../components/ui/SliderInput'
import { api, fetcher } from '../../lib/api'
import { offset } from '../nutrition/planner'
import { localDay } from './drafts'
import p from '../../screens/Plan.module.css'
import s from './Laboratory.module.css'
import t from './TrainingPlan.module.css'

const weekdays = ['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']
const labels = {planned:'Programada',skipped:'Omitida',completed:'Completada',replaced:'Sustituida',rescheduled:'Reprogramada'}
const colors = {fuerza:'--lane-fisico',movilidad:'--lane-habitos',caminar:'--ok',correr:'--lane-nutricion'}
const distance = (a,b) => (Date.parse(b)-Date.parse(a))/86400000
const monday = day => offset(day,-((new Date(day).getUTCDay()+6)%7))
const fmt = day => new Date(day+'T12:00:00').toLocaleDateString('es-MX',{day:'numeric',month:'short'})
const contains = (phase,day) => phase.start<=day && day<=phase.end

function Action({icon,label,onClick}) {
  return <button type="button" className={t.action} title={label} aria-label={label} onClick={onClick}>
    <Icon name={icon} size={15}/>
  </button>
}

function FormActions({close,label,disabled=false}) {
  return <div className={t.formActions}>
    <button type="button" onClick={close}>Cancelar</button>
    <button type="submit" className={s.primary} disabled={disabled}><Icon name="check" size={15}/>{label}</button>
  </div>
}

export function TimePicker({initial,name='hour',label='Hora',required=false}) {
  const [time,setTime]=useState(initial || '')
  function type(raw) {
    const digits=raw.replace(/^([0-9]):/,'0$1:').replace(/[^0-9]/g,'').slice(0,4)
    setTime(digits.length>2?digits.slice(0,2)+':'+digits.slice(2):digits)
  }
  return <div className={t.time}>
    <label>{label} <small>{required?'24 h':'opcional · 24 h'}</small>
      <span className={t.clock}>
        <Icon name="clock" size={17}/>
        <input aria-label={required?label:"Hora del entrenamiento"} required={required} name={name} value={time} onChange={e=>type(e.target.value)}
          onBlur={()=>{
            const digits=time.replace(':','')
            if (digits.length===3) type('0'+digits)
            if (digits.length===1 || digits.length===2) type(digits.padStart(2,'0')+'00')
          }}
          onFocus={e=>e.target.select()} inputMode="numeric" placeholder="hh:mm" pattern="([01][0-9]|2[0-3]):[0-5][0-9]"
          title="Hora de 00:00 a 23:59" autoComplete="off"/>
      </span>
    </label>
    <div className={t.hours}>
      {['07:00','12:00','18:00','20:00'].map(h=><button key={h} type="button" aria-pressed={time===h} onClick={()=>setTime(h)}>{h}</button>)}
      {time && !required && <Action label="Quitar hora" icon="x" onClick={()=>setTime('')}/>}
    </div>
  </div>
}

function MoveForm({item,day,today,save,close}) {
  const [target,setTarget]=useState('')
  const options=[['Hoy',today],['Mañana',offset(today,1)],['En una semana',offset(today,7)]]
  const valid=target && target>=today && target!==day
  return <form className={s.page+' '+t.editor} onSubmit={e=>{
    e.preventDefault()
    if (valid) save({action:'reschedule',id:item.id,target},target)
  }}>
    <div className={t.sectionTitle}><Icon name="calendar" size={16}/>Reprogramar sesión</div>
    <div className={t.shortcuts}>{options.filter(([,date])=>date!==day).map(([title,date])=>
      <button key={date} type="button" aria-pressed={date===target} onClick={()=>setTarget(date)}>{title}</button>)}</div>
    <label>Nueva fecha<input type="date" min={today} required value={target} onChange={e=>setTarget(e.target.value)}/></label>
    <small>{target===day?'Elige un día distinto.':'Se conserva la duración'+(item.hour?' y la hora de inicio ('+item.hour+').':'.')}</small>
    <FormActions label="Mover sesión" disabled={!valid} close={close}/>
  </form>
}

function PhaseForm({phase,day,phases,save,close}) {
  const [error,setError] = useState('')
  function submit(e) {
    e.preventDefault()
    const fields=Object.fromEntries(new FormData(e.currentTarget))
    if (fields.start>fields.end) return setError('Revisa el orden de las fechas.')
    if (phases.some(f=>f.id!==phase.id && f.end>=fields.start && f.start<=fields.end))
      return setError('Las fechas se cruzan con otra fase. Elige un intervalo libre.')
    save({...fields,id:phase.id,action:phase.id?'editPhase':'createPhase'},contains(fields,day)?day:fields.start)
  }
  const start = phase.start || (phases.length ? offset(phases.at(-1).end,1) : day)
  const [first,setFirst]=useState(start)
  const [last,setLast]=useState(phase.end || offset(start,27))
  const days=first && last ? distance(first,last)+1 : 0
  return <Card accent="var(--accent)">
    <form className={s.page+' '+t.phaseEditor} onSubmit={submit}>
      <div className={t.sectionTitle}><Icon name="calendar" size={18}/>{phase.id?'Editar fase':'Nueva fase'}
        {days>0 && <span>{days} días</span>}
      </div>
      <label>Nombre de la fase<input name="title" maxLength={100} required defaultValue={phase.title} placeholder="Fuerza y resistencia"/></label>
      <div className={t.dates}>
        <label>Inicio<input type="date" name="start" required value={first} onChange={e=>{setFirst(e.target.value);setError('')}}/></label>
        <label>Fin<input type="date" name="end" required min={first} value={last} onChange={e=>{setLast(e.target.value);setError('')}}/></label>
        <div className={t.shortcuts}>{[2,4,6,8].map(n=>
          <button type="button" key={n} disabled={!first} aria-pressed={days===n*7}
            onClick={()=>{setLast(offset(first,n*7-1));setError('')}}>{n} sem.</button>)}</div>
      </div>
      <small>Las sesiones se agrupan por fecha. Conservarán su día al cambiar los límites de la fase.</small>
      {error && <small role="alert">{error}</small>}
      <FormActions label="Guardar fase" close={close}/>
    </form>
  </Card>
}

function SessionForm({item,activities,save,close}) {
  const editor=useRef(null)
  useEffect(()=>{
    editor.current.scrollIntoView({block:'nearest'})
    editor.current.elements.title.focus({preventScroll:true})
  },[])
  const [activity,setActivity] = useState(item.activity || 'correr')
  const [minutes,setMinutes] = useState(item.minutes ?? 30)
  function submit(e) {
    e.preventDefault()
    save({...Object.fromEntries(new FormData(e.currentTarget)),activity,minutes,id:item.id,
      action:item.id?'editPlan':'plan',expectedStatus:item.status})
  }
  return <form ref={editor} onSubmit={submit} className={s.page+' '+t.editor}>
    <div className={t.sectionTitle}><Icon name={item.id?'edit':'plus'} size={16}/>{item.id?'Editar entrenamiento':'Nuevo entrenamiento'}</div>
    {['completed','replaced'].includes(item.status) && <small>Solo se editará el plan. Los datos de la sesión realizada se conservan en Registro.</small>}
    <label>Título del entrenamiento<input name="title" maxLength={100} defaultValue={item.details?.title} placeholder="Ej. Rodaje suave"/></label>
    <div className={t.sports} role="group" aria-label="Actividad">
      {activities.map(a=><button type="button" key={a.code} aria-pressed={a.code===activity} onClick={()=>setActivity(a.code)}>
        <Icon name={a.icon} size={15}/>{a.name}
      </button>)}
    </div>
    <div className={t.duration}>Duración
      <SliderInput name="minutes" label="Duración" required integer inputMin={1} scale={240} max={1440}
        step={5} value={minutes} suffix=" min" onChange={setMinutes}/>
    </div>
    <TimePicker initial={item.hour}/>
      <label>Etiquetas<input name="tags" maxLength={160} placeholder="Base, Exterior" defaultValue={item.details?.tags}/></label>
    <label>Descripción<textarea name="description" rows={2} placeholder="Detalles, series o recorrido" maxLength={1000} defaultValue={item.details?.description}/></label>
    <FormActions label={item.id?'Guardar cambios':'Añadir al plan'} close={close}/>
  </form>
}

function Tags({item}) {
  return <span className={p.scheduleTags}>
    {item.details.tags?.split(',').map(x=>x.trim()).filter(Boolean).map((tag,i)=>
      <span className={p.scheduleTag} key={i}>{tag}</span>)}
  </span>
}

export function TrainingPlan({user,day,setDay}) {
  const start=monday(day), today=localDay()
  const key='/api/training?user='+user+'&week=1&day='+start
  const {data,error,mutate:reload}=useSWR(key,fetcher,{keepPreviousData:true})
  const [form,setForm]=useState(null)
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  function go(date) {
    setDay(date)
    setForm(null)
    setMessage('')
  }
  async function save(fields,date=day) {
    if (busy) return
    setBusy(true)
    try {
      const source=fields.id && (form?.item.id===fields.id ? form.item :
        [...data.phases,...data.plans].find(item=>item.id===fields.id))
      await api.post('/api/training',{user,day,...fields,expectedVersion:source?.version})
      await mutate(k=>typeof k==='string' && (k.startsWith('/api/training?user='+user+'&') || k==='/api/agenda?user='+user || k==='/api/competition?user='+user || k==='/api/profile?user='+user))
      go(date)
    } catch (err) {
      if (err.message.startsWith('409')) setForm(null)
      setMessage(err.message.startsWith('409')?'La sesión o fase ya cambió. Revisa el plan.':'No se pudo guardar. Revisa los datos.')
      await reload()
    } finally {setBusy(false)}
  }
  if (error) return <p role="alert">No se pudo cargar la semana. <button onClick={()=>reload()}>Reintentar</button></p>
  if (!data) return <div className={s.skeleton} role="status" aria-label="Cargando plan"/>
  const {phases,plans,activities}=data
  const phase=phases.find(f=>contains(f,day))
  const sports=Object.fromEntries(activities.map(a=>[a.code,a]))
  const sessions=plans.filter(x=>x.day===day)
  const days=Array.from({length:7},(_,i)=>offset(start,i))
  const total=phase && distance(phase.start,phase.end)+1
  const elapsed=phase && Math.min(total,Math.max(0,distance(phase.start,today)+1))
  const close=()=>setForm(null)
  const dateIndex=days.indexOf(day)
  const editing=(mode,item={})=>{setForm({mode,item});setMessage('')}
  return <fieldset disabled={busy || start!==data.monday} className={t.body} aria-busy={start!==data.monday}>
    {import.meta.env.MODE==='fitquest' && <PlanChoice user={user} onSelect={date=>go(date||day)}/>}
    <div className={p.phases}>
      {phases.map((f,i)=>{
        const active=contains(f,today), done=f.end<today
        return <button type="button" key={f.id} title={f.title} aria-pressed={phase===f}
          className={[p.phasePill,phase===f?p.phasePillActive:'',done?p.phasePillDone:''].join(' ')}
          onClick={()=>go(active?today:f.start)}>
          <Icon name={done?'check-circle':active?'circle-dot':'calendar'} size={13} color={done?'var(--ok)':active?'var(--accent)':'var(--text-3)'}/>
          Fase {i+1}{active && <span className={p.phaseActiveTag}>ACTIVA</span>}
        </button>
      })}
      <button className={p.phasePill} type="button" onClick={()=>editing('phase')}><Icon name="plus" size={13}/>Nueva fase</button>
      <button className={p.phasePill} type="button" onClick={()=>go(today)}>Hoy</button>
    </div>
    {message && <p role="alert">{message}</p>}
    {form?.mode==='phase' ? <PhaseForm key={form.item.id || 'new'} phase={form.item} {...{phases,day,save,close}}/> :
      phase ? <Card className={t.phase}>
        <CardHeader title={phase.title}
          subtitle={fmt(phase.start)+' – '+fmt(phase.end)+' · '+Math.ceil(total/7)+' sem.'}
          action={<div className={t.controls+' '+t.tools}>
            <Action label="Editar fase" icon="edit" onClick={()=>editing('phase',phase)}/>
            <Action label="Eliminar fase" icon="trash" onClick={()=>{
              if (window.confirm('¿Eliminar esta fase? Las sesiones se conservarán en sus fechas.')) save({action:'removePhase',id:phase.id})
            }}/>
          </div>}/>
        <ProgressBar value={elapsed} max={total} color="var(--accent)" label={'Día '+elapsed+' de '+total} showPercent/>
      </Card> : <p className={t.muted}>Día sin fase. Puedes programar sesiones o crear una fase para estas fechas.</p>}
    <div className={t.columns}>
      <Card>
        <CardHeader title={start===monday(today)?'Semana actual':'Semana seleccionada'} subtitle={fmt(start)+' – '+fmt(days[6])+' · '+days[6].slice(0,4)}
          action={<div className={t.controls}>
            <Action icon="chevron-left" label="Semana anterior" onClick={()=>go(offset(day,-7))}/>
            <Action icon="chevron-right" label="Semana siguiente" onClick={()=>go(offset(day,7))}/>
          </div>}/>
        <div className={p.scheduleList}>
          {days.map((date,i)=>{
            const rows=plans.filter(x=>x.day===date && x.status!=='rescheduled')
            return <button type="button" key={date} className={p.scheduleRow+' '+t.line} data-selected={day===date}
              aria-pressed={day===date} onClick={()=>go(date)}>
              <span className={p.scheduleDay}>
                <span className={p.scheduleDayLabel+' display'}>{date.slice(-2)}</span>
                <span className={p.scheduleDayFull}>{weekdays[i]}</span>
              </span>
              {rows.length ? <>
                <span className={p.scheduleInfo}>
                  {rows.map(item=><span key={item.id} className={t.preview}>
                    <span className={p.scheduleTitle}>{item.details.title || sports[item.activity].name}</span>
                  </span>)}
                  {rows.length===1 && <Tags item={rows[0]}/>}
                </span>
                <span className={p.scheduleRight}>
                  <span className={p.scheduleTipo} style={{color:'var('+(colors[rows[0].activity] || '--ok')+')'}}>
                    {rows.length>1?rows.length+' sesiones':sports[rows[0].activity].name}
                  </span>
                  <span className={p.scheduleDur+' mono'}>{rows.reduce((a,x)=>a+x.minutes,0)} min</span>
                </span>
              </> : <span className={p.scheduleEmpty}>Sin programar</span>}
            </button>
          })}
        </div>
      </Card>
      <Card>
        <CardHeader title={weekdays[dateIndex]+' · '+fmt(day)} subtitle={phase?.title || 'Entrenamiento'}
          action={<div className={t.controls}>
            <Action icon="chevron-left" label="Día anterior" onClick={()=>go(offset(day,-1))}/>
            <Action icon="chevron-right" label="Día siguiente" onClick={()=>go(offset(day,1))}/>
          </div>}/>
        {!sessions.length && <p className={t.muted}>Sin entrenamientos programados.</p>}
        {sessions.map(x=><article className={t.session} key={x.id} aria-label={x.details.title || sports[x.activity].name}>
          <div className={t.heading}>
            <Icon name={sports[x.activity].icon} size={18} color="var(--accent)"/>
            <strong>{x.details.title || sports[x.activity].name}</strong>
            {x.status==='planned' && <div className={t.tools}>
              <Action label="Eliminar entrenamiento" icon="trash" onClick={()=>{
                if (window.confirm('¿Quitar esta sesión del plan y de Pendientes?')) save({action:'removePlan',id:x.id})
              }}/>
            </div>}
          </div>
          <small>{[x.hour,sports[x.activity].name,x.minutes+' min',labels[x.status]].filter(Boolean).join(' · ')}</small>
          <Tags item={x}/>
          {x.details.description && <p>{x.details.description}</p>}
          {import.meta.env.MODE !== "fitquest" && x.details.sample && <span className="lab-note">Entrenamiento de ejemplo</span>}
          {message && form?.item.id===x.id && <small role="alert">{message}</small>}
          {form?.item.id===x.id && form.mode==='move' ?
            <MoveForm item={x} {...{day,today,save,close}}/> :
            form?.item.id===x.id && form.mode==='edit' ?
              <SessionForm key={x.id} {...{activities,save,close}} item={x}/> :
              <div className={t.sessionActions}>
                {x.status!=='rescheduled' && <button type="button" aria-label="Editar entrenamiento" onClick={()=>editing('edit',x)}><Icon name="edit" size={15}/>Editar</button>}
                {x.status==='planned' && <>
                  <button type="button" onClick={()=>editing('move',x)}><Icon name="calendar" size={15}/>Reprogramar</button>
                  {day<=today && <button type="button" onClick={()=>save({action:'skip',id:x.id})}><Icon name="skip" size={14}/>Omitir</button>}
                </>}
                {x.status==='skipped' && <button type="button" onClick={()=>save({action:'restore',id:x.id})}><Icon name="undo" size={14}/>Deshacer omisión</button>}
              </div>}
        </article>)}
        {form?.mode==='new' ? <SessionForm {...{activities,save,close}} item={form.item}/> :
          <button className={t.add} onClick={()=>editing('new')}><Icon name="plus" size={16}/>Añadir entrenamiento</button>}
      </Card>
    </div>
  </fieldset>
}
