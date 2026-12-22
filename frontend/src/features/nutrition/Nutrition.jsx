import { useState, Fragment, useRef } from 'react'
import useSWR, { mutate } from 'swr'
import { api, fetcher } from '../../lib/api'
import { Icon } from '../../components/ui/Icon'
import { localDay } from '../lab/drafts'
import {TimePicker} from '../lab/TrainingPlan'
import { ChoiceMenu } from '../lab/PeriodMenu'
import { Card, CardHeader } from '../../components/ui/Card'
import { categories, dayTotals, nutrients, offset, warnings, weeklyNeeds } from './planner'
import s from '../lab/Laboratory.module.css'
import styles from './Nutrition.module.css'

function Bars({ meals, targets }) {
  const totals = dayTotals(meals)
  return <div>
    <div className={s.grid}>
      {Object.entries(nutrients).map(([key,title]) => <label key={key}>
        {title} · {totals[key]} {key==='energy' ? 'kcal' : 'g'}
        {targets[key] ? <><progress aria-label={title} value={totals[key]} max={targets[key][1]} />
        <small>Objetivo {targets[key].join(' – ')}</small></> : <small>Sin objetivo</small>}
      </label>)}
    </div>
    {meals.length>0 && Object.keys(nutrients).every(k=>targets[k]) && <p className={s.note}>{warnings(totals,targets).join(' · ')}</p>}
  </div>
}

const dateLabel=(day,options)=>new Date(day+'T12:00:00').toLocaleDateString('es-MX',options)

function Schedule({data,day,setDay,save,weekly,setWeekly}) {
  const dates=Array.from({length:7},(_,i)=>offset(data.monday,i))
  const [editing,edit]=useState(null)
  const [failed,setFailed]=useState(false)
  const dialog=useRef(null)
  const today=localDay()
  const recipes=new Map(data.recipes.map(r=>[r.id,r]))
  const slots=new Map(data.planned.map(p=>[p.day+p.slot_id,recipes.get(p.recipe_id)]))
  const meals=date=>data.slots.map(slot=>slots.get(date+slot.id)).filter(Boolean)
  const totals=dayTotals(meals(day))
  const short={day:'numeric',month:'short'}
  function cell(date,slot,detail=false){
    const meal=slots.get(date+slot.id)
    const label=slot.label+' · '+dateLabel(date,short)
    return <button type="button" key={date+slot.id} data-filled={!!meal} data-meal={detail?'detail':'week'}
      className={styles.cell} title={label+' · '+(meal?.name||'Elegir comida')}
      aria-label={label+' · '+(meal?.name||'Elegir comida')} onClick={()=>{
        setFailed(false)
        edit({date,slot,meal})
        dialog.current.showModal()
      }}>
      {detail && <span className={styles.hour}>{slot.label}<small>{slot.time}</small></span>}
      <span className={styles.dish}>{meal?.name || (detail?'Elegir comida':'+')}</span>
      {meal && <small>{meal.macros.energy} kcal{detail?' · '+meal.macros.protein+' g proteína':''}</small>}
    </button>
  }
  async function choose(id){
    const {date,slot}=editing
    setFailed(false)
    if (await save({action:'place',day:date,slot:slot.id,id})) dialog.current?.close()
    else setFailed(true)
  }
  return <section className={styles.calendar} aria-label="Calendario de comidas">
    <div className={styles.toolbar}>
      <button type="button" aria-label="Semana anterior" onClick={()=>setDay(offset(day,-7))}>‹</button>
      <strong>{dateLabel(dates[0],short)} – {dateLabel(dates[6],{...short,year:'numeric'})}</strong>
      <button type="button" aria-label="Semana siguiente" onClick={()=>setDay(offset(day,7))}>›</button>
      <button type="button" onClick={()=>setDay(today)}>Hoy</button>
      <button type="button" className={styles.mode} onClick={()=>setWeekly(!weekly)}>{weekly?'Mostrar día':'Mostrar semana'}</button>
    </div>
    <div className={styles.week} data-week={weekly}>
      <span className={styles.corner}>Horario</span>
      {dates.map(date=><button type="button" key={date} className={styles.date} data-date={date}
        aria-pressed={day===date} aria-current={date===today?'date':undefined} onClick={()=>{setDay(date);setWeekly(false)}}>
        <span>{dateLabel(date,{weekday:'short'}).replace('.','')}</span><strong>{Number(date.slice(-2))}</strong>
        <small>{meals(date).length?dayTotals(meals(date)).energy+' kcal':'—'}</small>
        <span className={styles.dots} aria-label={meals(date).length+' comidas'}>{data.slots.map(slot=>
          <i key={slot.id} data-full={!!slots.get(date+slot.id)}/>)}</span>
      </button>)}
      {weekly && data.slots.map(slot=><Fragment key={slot.id}>
        <span className={styles.hour}>{slot.label}<small>{slot.time}</small></span>
        {dates.map(date=>cell(date,slot))}
      </Fragment>)}
    </div>
    <div className={styles.detail} data-week={weekly}>
      <strong>{dateLabel(day,{weekday:'long',...short})} · {totals.energy} kcal</strong>
      {data.slots.map(slot=>cell(day,slot,true))}
      <Bars meals={meals(day)} targets={data.targets}/>
    </div>
    <dialog ref={dialog} className={styles.chooser} aria-label="Elegir comida">
      {editing && <>
        <div className={s.item}><strong>{editing.slot.label} · {dateLabel(editing.date,short)}</strong>
          <button type="button" onClick={()=>dialog.current.close()} aria-label="Cerrar menú"><Icon name="x" size={16}/></button></div>
        {failed && <p role="alert">No se guardó la comida. Vuelve a intentarlo.</p>}
        {editing.meal && <button type="button" onClick={()=>choose(null)}>Quitar del plan</button>}
        {!data.recipes.length && <p>Crea tu primera receta en Menú.</p>}
        {Object.entries(categories).map(([key,label])=>{
          const list=data.recipes.filter(r=>r.category===key)
          return list.length>0 && <section key={key}><small>{label}</small>
            {list.map(r=><button type="button" key={r.id} data-recipe={r.id} aria-pressed={editing.meal?.id===r.id} onClick={()=>choose(r.id)}>
              <span>{r.name}</span><small>{r.macros.energy} kcal · {r.macros.protein} g proteína</small>
            </button>)}
          </section>
        })}
      </>}
    </dialog>
  </section>
}

function Catalog({data,save,food}) {
  const [item,setItem] = useState(null)
  const list = food ? data.inventory : data.recipes
  const groups = [...new Set(list.map(row=>row.category))]
  async function submit(e) {
    e.preventDefault()
    const fd = new FormData(e.currentTarget)
    const changes = { name:fd.get('name'), category:fd.get('category'), id:item.id }
    if (food) {
      changes.action='ingredient'
      changes.unit=item.unit || fd.get('unit')
      for (const key of ['amount',...Object.keys(nutrients)]) changes[key]=Number(fd.get(key))
    } else {
      changes.action='recipe'
      changes.parts=data.inventory.map(i=>({id:i.id,amount:Number(fd.get(i.id))})).filter(i=>i.amount>0)
      if (!changes.parts.length) return window.alert('Añade al menos un ingrediente con cantidad.')
    }
    if (await save(changes)) setItem(null)
  }
  async function archive() {
    if (confirm('¿Archivar este elemento? Se conservarán los consumos anteriores.') &&
        await save({action:food?'archiveFood':'archiveRecipe',id:item.id})) setItem(null)
  }
  if (item) return <form className={s.stack} onSubmit={submit}>
    <div className={s.row}>
      <label>Nombre<input required maxLength="120" name="name" defaultValue={item.name}/></label>
      <label>Categoría
        {food ? <input required name="category" list="food-groups" defaultValue={item.category}/> :
          <select className={s.select} name="category" defaultValue={item.category}>
            {Object.entries(categories).map(([k,v])=><option key={k} value={k}>{v}</option>)}
          </select>}
      </label>
      <datalist id="food-groups">{groups.map(g=><option key={g} value={g}/>)}</datalist>
      {food && <label>Unidad
        <select className={s.select} name="unit" disabled={!!item.id} defaultValue={item.unit}>
          {['g','ml','unidad'].map(u=><option key={u}>{u}</option>)}
        </select>
      </label>}
    </div>
    <p className={s.note}>{food ? 'Nutrientes por 100 g, 100 ml o una unidad.' : 'Cantidades por porción. Deja en blanco los ingredientes que no utilizas.'}</p>
    <div className={s.grid}>
      {food ? Object.entries({amount:'Existencias',...nutrients}).map(([key,label])=>
        <label key={key}>{label}<input name={key} type="number" min="0" step="any" required defaultValue={item[key] ?? 0}/></label>
      ) : data.inventory.map(i=><label key={i.id}>{i.name} · {i.unit}
        <input name={i.id} type="number" min="0" step="any" defaultValue={item.parts?.find(p=>p.id===i.id)?.amount}/>
      </label>)}
    </div>
    <div className={s.row}>
      <button className={s.primary}>Guardar</button>
      <button type="button" onClick={()=>setItem(null)}>Cancelar</button>
      {item.id && <button type="button" onClick={archive}>Archivar</button>}
    </div>
  </form>
  return <>
    <button type="button" onClick={()=>setItem({})}>{food?'+ Ingrediente':'+ Receta'}</button>
    {groups.map(group=><section className={s.stack} key={group}>
      <strong>{food ? group : categories[group]}</strong>
      <div className={s.grid}>
        {list.filter(row=>row.category===group).map(row=><button className={styles.recipe} type="button" key={row.id} onClick={()=>setItem(row)}>
          <span>{row.name}</span>
          <small>{food ? row.amount+' '+row.unit : row.macros.energy+' kcal · '+row.macros.protein+' g proteína'}</small>
        </button>)}
      </div>
    </section>)}
  </>
}

function Shopping({data}) {
  const rows = weeklyNeeds(data)
  if (!rows.length) return <div className={styles.shoppingEmpty}><Icon name="utensils" size={24}/><div><strong>Tu lista de compras</strong><p>Elige recetas en el plan semanal para ver qué ingredientes te faltan.</p></div></div>
  return [...new Set(rows.map(x=>x.category))].map(group=><div key={group}>
    <strong>{group}</strong>
    {rows.filter(r=>r.category===group).map(r=><div className={s.item} key={r.id}>
      <span>{r.name}</span><small>Necesitas {r.required} {r.unit} · Hay {r.amount} {r.unit}</small>
      <strong>{r.missing ? 'Comprar '+r.missing+' '+r.unit : 'Suficiente'}</strong>
    </div>)}
  </div>)
}

function Bounds({name,title,initial}){
  const [pair,setPair]=useState(initial || ['',''])
  const max=Math.max(name==='energy'?4500:500,...pair.map(Number))
  function update(i,v){setPair(pair.map((x,j)=>i===j?v:x))}
  return <div className={styles.bounds}>
    <strong>{title}</strong>
    <div className={styles.track} style={{'--from':100*Number(pair[0])/max+'%','--to':100*Number(pair[1])/max+'%'}}>
      {pair.map((v,i)=><input key={i} type="range" aria-label={title+(i?' máximo':' mínimo')} min="0" max={max}
        value={v||0} onChange={e=>update(i,e.target.value)}/>)}
    </div>
    <div className={s.pair}>{['Mínimo','Máximo'].map((hint,i)=><label key={hint}>{hint}
      <input type="number" min="0" step="any" name={name} required value={pair[i]} onChange={e=>update(i,e.target.value)}/>
    </label>)}</div>
    {pair.every(x=>x!=='') && Number(pair[0])>=Number(pair[1]) && <small role="alert">El máximo debe superar al mínimo.</small>}
  </div>
}

export function Targets({ data,save }) {
  async function submit(e) {
    e.preventDefault()
    const fd = new FormData(e.currentTarget)
    const ranges = Object.fromEntries(Object.keys(nutrients).map(k=>[k,fd.getAll(k).map(Number)]))
    const times = Object.fromEntries(data.slots.map(slot=>[slot.id,fd.get(slot.id)]))
    await save({action:'targets',...ranges,times})
  }
  return <form className={s.stack} onSubmit={submit}>
    <div className={s.grid}>
      {Object.entries(nutrients).map(([k,label])=><Bounds key={k} name={k} title={label} initial={data.targets[k]}/>)}
    </div>
    <strong>Horarios de comidas</strong>
    <div className={s.grid}>
      {data.slots.map(slot=><TimePicker key={slot.id} label={slot.label} name={slot.id} required initial={slot.time}/>)}
    </div>
    <button className={s.primary}>Guardar objetivos personales</button>
  </form>
}

export function Nutrition({user,day,setDay}) {
  const [weekly,setWeekly] = useState(true)
  const [tab,setTab] = useState('Plan semanal')
  const [message,setMessage] = useState('')
  const [busy,setBusy] = useState(false)
  const key = '/api/nutrition?user='+user+'&day='+day
  const {data,error,mutate:reload} = useSWR(key,fetcher,{revalidateOnMount:true})
  async function save(body) {
    if (busy) return false
    setBusy(true)
    try {
      const result = await api.post('/api/nutrition',{user,day,...body})
      await reload(result,false)
      await mutate(k=>typeof k==='string' && k.startsWith('/api/nutrition?user='+user+'&') && k!==key)
      mutate('/api/agenda?user='+user)
      if (body.action==='targets') mutate('/api/habit-settings?user='+user)
      setMessage('Cambios guardados')
      return true
    } catch {
      setMessage('No se guardó. Revisa cantidades, rangos y referencias a recetas.')
      return false
    } finally {setBusy(false)}
  }
  if (error) return <p role="alert">No se pudo consultar el plan.</p>
  if (!data) return <div className={s.skeleton} role="status" aria-label="Cargando nutrición"/>
  return <Card>
    <fieldset className={styles.panel} disabled={busy}>
      <div className={styles.nav}>
        {['Plan semanal','Menú','Inventario','Compras','Objetivos'].map(t=>
          <button type="button" key={t} aria-pressed={tab===t} onClick={()=>{setTab(t);setMessage('')}}>{t}</button>)}
        {['Plan semanal','Compras'].includes(tab) && <input type="date" aria-label="Ir a fecha" value={day}
          onChange={e=>{if(e.target.value && e.target.validity.valid) setDay(e.target.value)}}/>}
      </div>
      {tab==='Plan semanal' && <Schedule {...{data,day,setDay,save,weekly,setWeekly}}/>}
      {tab==='Menú' && <Catalog data={data} save={save} food={false}/>}
      {tab==='Inventario' && <Catalog data={data} save={save} food/>}
      {tab==='Compras' && <Shopping data={data}/>}
      {tab==='Objetivos' && <Targets data={data} save={save}/>}
    </fieldset>
    <p role="status" className={s.note}>{message}</p>
  </Card>
}


function MacroTotals({preview,change,targets}) {
  const {extra,calculated,effective,overrides}=preview
  const [locked,setLocked]=useState(true)
  const [empty,setEmpty]=useState(null)
  function edit(field,key,raw) {
    const updated={...preview[field]}
    if (raw==='') delete updated[key]
    else updated[key]=Number(raw)
    change(field,updated)
  }
  return <section className={styles.totals}>
    <CardHeader title="Totales del día" subtitle={Object.keys(overrides).length
      ? 'Los valores ajustados se mantienen hasta que restaures el cálculo.'
      : 'Comidas registradas y extras.'}
      action={<button type="button" className={styles.lock} data-locked={locked} title={locked?'Editar totales':'Bloquear totales'}
        aria-label={locked?'Editar totales':'Bloquear totales'} onClick={()=>setLocked(!locked)}>
        <Icon name={locked?'lock':'unlock'} size={16}/>
      </button>}/>
    <div className={styles.numbers}>{Object.entries(nutrients).map(([key,label])=>{
      const unit=key==='energy'?'kcal':'g'
      const custom=key in overrides
      return <div key={key} className={styles.total} data-adjusted={custom}>
        <label>{label}
          <span>
            {locked ? <output aria-label={label} data-total={key}>{effective[key]??'—'}</output> :
            <input name={key} aria-label={label} type="number" min="0" step="any" inputMode="decimal"
              value={empty===key?'':effective[key]??''} placeholder="—"
              onFocus={e=>e.target.select()} onBlur={()=>setEmpty(null)}
              onChange={e=>{
                setEmpty(e.target.value===''?key:null)
                edit('overrides',key,e.target.value)
              }}/>}
            {unit}
          </span>
        </label>
        {targets[key] && <small>Meta {targets[key].join('–')}</small>}
        {custom && !locked && <button type="button" title={'Restaurar '+label} aria-label={'Restaurar '+label}
          onClick={()=>edit('overrides',key,'')}>
          <Icon name="undo" size={12}/>Auto · {calculated[key]??'—'}
        </button>}
      </div>
    })}</div>
    <details className={styles.extras}>
      <summary>Macros adicionales <Icon name="chevron-down" size={14}/></summary>
      <div className={s.grid}>{Object.entries(nutrients).map(([key,label])=>
        <label key={key}>{label} · {key==='energy'?'kcal':'g'}
          <input name={'extra-'+key} type="number" min="0" step="any" value={extra[key]??''} placeholder="—"
            onChange={e=>edit('extra',key,e.target.value)}/>
        </label>)}</div>
    </details>
  </section>
}

export function DailyMeals({preview,change,menu,loading,mealTarget}) {
  if (!menu) return <div className={s.skeleton} role="status">{loading?'':'No se pudo abrir el menú.'}</div>
  const {cards,selected,count}=preview
  return <Card>
    <CardHeader title="Comidas del día" subtitle="Toca una tarjeta para marcar la comida o elige una receta."
      action={<strong className="mono" style={{color:'var(--warn)'}}>{count} / {mealTarget}</strong>}/>
    <div className={styles.daily}>
      {cards.map(({slot,planned,recipe,id,saved})=>{
        function set(value) {
          const next={...selected}
          if (value===(saved?saved.id || 'marked':null)) delete next[slot.id]
          else next[slot.id]=value
          change('slots',Object.keys(next).length?next:null)
        }
        return <div key={slot.id} className={styles.slot+' '+(id?styles.eaten:'')}>
          <button type="button" className={styles.meal} aria-label={'Marcar '+slot.label} aria-pressed={!!id} onClick={()=>set(id?null:planned?.id || 'marked')}>
            <strong>{slot.label}</strong><small>{slot.time} · {id?'Consumida':planned?.name || 'Sin plan'}</small>
          </button>
          <ChoiceMenu label={slot.label} className={styles.picker} value={id||''} onChange={v=>set(v||null)}
            options={[
              {value:'',label:'Sin consumir',icon:'x'},
              {value:'marked',label:'Sin receta',icon:'check-circle'},
              ...(recipe && !menu.recipes.some(r=>r.id===id) ? [recipe] : []).concat(menu.recipes)
                .map(r=>({value:r.id,label:r.id===recipe?.id?recipe.name:r.name,
                  detail:(r.id===recipe?.id?recipe:r).macros.energy+' kcal'})),
            ]}/>
          <small className={styles.mealSummary}>{recipe &&
            <><span>{recipe.macros.energy} kcal</span><span>{recipe.macros.protein} g de proteína</span></>}</small>
        </div>
      })}
    </div>
    <MacroTotals preview={preview} change={change} targets={menu.targets}/>
  </Card>
}
