import {useState} from 'react'
import {Card,CardHeader} from '../../components/ui/Card'
import {FieldRow} from '../../components/ui/FieldRow'
import {SliderInput} from '../../components/ui/SliderInput'
import {Icon} from '../../components/ui/Icon'
import {initialHabits} from './habitDefaults'
import limits from '../../config/recordLimits.json'
import old from '../../screens/Registro.module.css'
import s from './Laboratory.module.css'
import ui from './DiaryPanels.module.css'

const bodyGroups = [
  ['Porcentajes','droplet',[
    ['bodyFat','Grasa corporal','%'],['water','Agua corporal','%'],['protein','Proteína corporal','%'],
  ]],
  ['Masa y distribución','scale',[
    ['fatMass','Masa grasa','kg'],['bone','Masa ósea','kg'],['visceral','Grasa visceral','índice'],
  ]],
  ['Otros indicadores','activity',[
    ['age','Edad metabólica','años'],['score','Puntuación','pts'],['obesity','Nivel de obesidad',''],
  ]],
]
const bodyMetrics=bodyGroups.flatMap(([, ,metrics])=>metrics)
const numeric = e=>e.target.value==='' ? null : e.target.valueAsNumber

function BodyComposition({body,change}) {
  function set(key,value) {
    const updated={...body}
    if (value==null || value==='') delete updated[key]
    else updated[key]=value
    change('body',updated)
  }
  return <div className={ui.composition}>
    {bodyGroups.map(([name,icon,metrics])=><section key={name}>
      <h4><Icon name={icon} size={15}/>{name}</h4>
      <div className={ui.readings}>
        {metrics.map(([key,title,unit])=>unit==='%' ?
          <div key={key} className={ui.percent}>
            <span>{title}</span>
            <ClearableField label={title} value={body[key]} onClear={()=>set(key,null)}>
              <SliderInput label={title} name={key} suffix="%" max={100} step={0.1} color="var(--ok)"
                value={body[key]} onChange={value=>set(key,value)}/>
            </ClearableField>
          </div> :
          <label key={key} className={ui.reading}>
            {title}
            <span>
              {unit ? <input name={key} aria-label={title} inputMode="decimal" type="number" min="0" step="any"
                placeholder="—" value={body[key]??''} onChange={e=>set(key,numeric(e))}/> :
                <input name={key} aria-label={title} placeholder="Según tu báscula" maxLength={100}
                  value={body[key]??''} onChange={e=>set(key,e.target.value)}/>}
              {unit}
            </span>
          </label>)}
      </div>
    </section>)}
  </div>
}

export function Health({values,change,snapshot,day}) {
  const body=values.body || {}
  const labs=values.labs || []
  const [error,setError]=useState('')
  function add(e) {
    e.preventDefault()
    const f=new FormData(e.currentTarget)
    const name=f.get('name').trim(), unit=f.get('unit').trim()
    if (!name || !unit || labs.some(x=>x.name.toLowerCase()===name.toLowerCase())) {
      setError('Revisa el nombre, la unidad o si el análisis ya está en la lista.')
      return
    }
    change('labs',[...labs,{name,unit,value:Number(f.get('result'))}])
    setError('')
    e.currentTarget.reset()
  }
  return <Card accent="var(--ok)">
      <CardHeader title="Mediciones" subtitle="El último valor se muestra como referencia. Escribe para registrar."/>
      <div className={s.pair}>
        {[['peso','Peso','kg'],['cintura','Cintura','cm']].map(([key,title,unit])=>{
          const prior=snapshot.previous[key], current=values[key]
          const delta=prior!=null && current!=null ? +(current-prior).toFixed(2) : null
          return <FieldRow key={key} label={title} hint={delta==null?'':(delta>0?'+':'')+delta+' '+unit}>
            <div className={old.numWrap}>
              <input type="number" inputMode="decimal" aria-label={title} className={old.numInput}
                name={key} step={limits[key].step} min="0.01" max={limits[key].max} placeholder={prior ?? ''}
                value={current ?? ''} onChange={e=>change(key,numeric(e))}/>
              <span className={old.numUnit}>{unit}</span>
            </div>
          </FieldRow>
        })}
      </div>
      <div className={ui.optional}>
        {['body','labs'].map(group=>{
          const history=snapshot.history.filter(row=>row.day!==day && row[group] && Object.keys(row[group]).length)
          const count=group==='body'?Object.keys(body).length:labs.length
          return <details key={group}>
            <summary>
              <Icon name={group==='body'?'scale':'lab'} size={16}/>
              {group==='body'?'Composición corporal':'Laboratorio'}
              <small>{count || 'Opcional'}</small>
              <Icon name="chevron-down" size={15}/>
            </summary>
            {group==='body' ? <BodyComposition body={body} change={change}/> : <>
              {labs.map((item,i)=><div className={s.item} key={i}>
                {item.name} · {item.value} {item.unit}
                <button type="button" onClick={()=>change('labs',labs.filter((_,j)=>i!==j))} aria-label="Quitar análisis"><Icon name="x" size={14}/></button>
              </div>)}
              <form className={ui.labForm} onSubmit={add}>
                <label>Prueba<input required maxLength="80" name="name" /></label>
                <label>Resultado<input required type="number" min="0" step="any" name="result"/></label>
                <label>Unidad<input required name="unit" maxLength="30"/></label>
                <button title="Añadir al registro" aria-label="Añadir al registro"><Icon name="plus" size={16}/></button>
              </form>
              {error && <p role="alert">{error}</p>}
            </>}
            {history.length>0 && <div className={ui.history}>
              <h4>Historial</h4>
              {history.map(row=><div key={row.day}>
                <time>{row.day}</time>
                <small>{group==='body' ? bodyMetrics.filter(([k])=>row.body[k]!=null).map(([k,t,u])=>t+' '+row.body[k]+' '+u).join(' · ')
                  : row.labs.map(x=>x.name+' '+x.value+' '+x.unit).join(' · ')}</small>
              </div>)}
            </div>}
          </details>
        })}
      </div>
    </Card>
}

export function ClearableField({label,value,onClear,children}) {
  return <div className={s.clearable}>
    {children}
    {value!=null && <button type="button" className={s.clear} title={'Quitar dato de '+label}
      aria-label={'Quitar dato de '+label} onClick={onClear}>
      <Icon name="x" size={16}/>
    </button>}
  </div>
}

export function Rest({values,change,clearSleep,targets}) {
  const slider=(key,label,unit,min,scale)=>
    <ClearableField label={key==='sueño'?'Horas y calidad del sueño':label} value={values[key]}
      onClear={key==='sueño'?clearSleep:()=>change(key,null)}>
      <SliderInput name={key} label={label} suffix={unit} {...limits[key]} min={min} scale={scale}
        value={values[key]} color="var(--lane-descanso)" onChange={v=>change(key,v)}/>
    </ClearableField>
  return <>
    <Card>
      <CardHeader title="Sueño" subtitle="Cuéntame de anoche"/>
      <div className={old.formStack}>
        <FieldRow label="Horas de sueño" hint={'objetivo '+(targets.sueño??8)+' h'}>
          {slider('sueño','Horas de sueño',' h',0,12)}
        </FieldRow>
        {(values.sueño>0 || values.calidad_sueño!=null) && <FieldRow label="Calidad del sueño" hint="1 = fatal · 10 = perfecto">
          {slider('calidad_sueño','Calidad del sueño','/10',1,10)}
        </FieldRow>}
        <FieldRow label="Siesta" hint="opcional">{slider('siesta','Siesta',' min',0,180)}</FieldRow>
      </div>
    </Card>
    <Card>
      <CardHeader title="Estado general" subtitle="Cómo te sientes hoy"/>
      <FieldRow label="Mood del día">
        <ClearableField label="Mood del día" value={values.mood} onClear={()=>change('mood',null)}>
          <div className={old.moodGrid}>{['Muy mal','Mal','OK','Bien','Genial'].map((name,i)=>
            <button type="button" key={name} className={old.moodBtn} aria-pressed={values.mood===i+1}
              onClick={()=>change('mood',values.mood===i+1?null:i+1)}>
              <Icon name={['angry','frown','meh','smile','laugh'][i]} size={21}/>
              <span className={old.moodLabel}>{name}</span>
            </button>)}</div>
        </ClearableField>
      </FieldRow>
    </Card>
  </>
}

export function Habits({snapshot,values,change}) {
  const list=(snapshot.habits.length?snapshot.habits:initialHabits).filter(h=>!h.archived)
  const custom=values.custom || {}
  return <>
    {[...new Set(list.map(h=>h.category))].map(group=><section key={group} className={s.stack}>
      <h3 className={ui.category}>{group}</h3>
      <div className={ui.habits}>
      {list.filter(h=>h.category===group).map(h=>{
        const key=h.key, isNew=key.startsWith('custom-'), multi=h.style==='multi'
        const picked=Array.isArray(custom[key])?custom[key].filter(x=>h.options.includes(x)):[]
        const value=multi?picked.length:isNew?(Array.isArray(custom[key])?custom[key].length:custom[key]):values[key]
        const active=value!=null && (!multi || picked.length>0)
        const done=active && (h.direction==='+'?value>=h.target:value<=h.target)
        function set(v) {
          if (!isNew && !multi) return change(key,v)
          const next={...custom}
          if (v==null) delete next[key]
          else next[key]=v
          change('custom',next)
        }
        const state=done?'Completado':active?'Registrado':'Sin registrar'
        return <div key={key} className={old.habitCard+' '+ui.habit} data-active={active}>
          <button className={ui.habitTitle} type="button" aria-pressed={active}
            onClick={()=>multi?set(active?[]:h.options):set(active?null:h.target)}>
            <Icon name={h.icon} size={17}/>
            <span>{h.name}</span>
            <span role="img" aria-label={state} title={state}>
              <Icon name={done?'check-circle':active?'circle-dot':'circle'} size={17}/>
            </span>
          </button>
          <small>{h.style==='binary'?'Sí o no':h.direction==='+'?'≥':'≤'} {h.style!=='binary' && [h.target,' ',h.target===1 && h.unit==='veces'?'vez':h.unit]}</small>
          {multi ? <div className={ui.options}>{h.options.map(option=>
            <button key={option} aria-pressed={picked.includes(option)} onClick={()=>set(picked.includes(option)?picked.filter(x=>x!==option):[...picked,option])}>{option}</button>)}</div>
          : h.style==='binary'? <div className={ui.options}>{['No','Sí'].map((text,i)=>
            <button key={i} aria-pressed={value===i} onClick={()=>set(value===i?null:i)}>{text}</button>)}</div>
          : h.style==='buttons'? <div className={ui.options}>{Array.from({length:Math.min(30,Math.max(4,Math.ceil(h.target)+1))},(_,i)=>
            <button key={i} aria-pressed={value===i} onClick={()=>set(i)}>{i}</button>)}</div>
          : h.style==='slider'? <SliderInput label={h.name} name={key} value={value} onChange={set}
             max={Math.min(1e9,Math.max(10,h.target*2))} {...limits[key]} color="var(--lane-habitos)" suffix={' '+h.unit}/>
          : <input type="number" name={key} aria-label={h.name} min="0" step="any" value={value??''} onChange={e=>set(numeric(e))}/>}
        </div>
      })}
      </div>
    </section>)}
  </>
}
