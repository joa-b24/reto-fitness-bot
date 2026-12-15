import {useEffect, useRef, useState} from 'react'
import {Icon} from '../../components/ui/Icon'
import s from './Laboratory.module.css'

export function PeriodMenu({windows=[],index,onChange}) {
  const options=[{value:-1,label:'Semana actual',icon:'calendar'},...windows.map((w,i)=>({
    value:i,label:w.label,annual:w.annual,icon:w.annual?'trophy':'flag',
    detail:w.annual?'Anual':w.start.slice(0,4),title:w.annual?w.label:w.label+' · '+w.start.slice(0,4),
  }))]
  return <ChoiceMenu label="Periodo de clasificación" value={index} options={options} onChange={onChange}/>
}

export function ChoiceMenu({label,options,value,onChange,className=''}) {
  const [open,setOpen]=useState(false)
  const [above,setAbove]=useState(false)
  const root=useRef(null)
  const trigger=useRef(null)
  const selected=options.find(o=>o.value===value) || options[0]
  const [right,setRight]=useState(false)
  useEffect(()=>{
    if (!open) return
    const outside=e=>{if (!root.current.contains(e.target)) setOpen(false)}
    document.addEventListener('pointerdown',outside)
    const active=root.current.querySelector('[aria-checked=true]')
    active?.focus({preventScroll:true})
    if (active) {
      const menu=active.parentElement
      menu.scrollTop=active.offsetTop-(menu.clientHeight-active.offsetHeight)/2
    }
    return ()=>document.removeEventListener('pointerdown',outside)
  },[open])
  function show(){
    const rect=trigger.current.getBoundingClientRect()
    const main=trigger.current.closest('main')
    const edge=main ? main.getBoundingClientRect().left+main.clientWidth : window.innerWidth
    setRight(rect.left+280>Math.min(edge,window.innerWidth))
    setAbove(window.innerHeight-rect.bottom<320 && rect.top>window.innerHeight/2)
    setOpen(true)
  }
  function close(){
    setOpen(false)
    trigger.current.focus({preventScroll:true})
  }
  function keys(e){
    if(e.key==='Escape') return close()
    if(!['ArrowDown','ArrowUp','Home','End'].includes(e.key)) return
    e.preventDefault()
    if(!open) return show()
    const rows=Array.from(root.current.querySelectorAll('[role=menuitemradio]'))
    const i=rows.indexOf(document.activeElement)
    const next=e.key==='Home'?0:e.key==='End'?rows.length-1:i+(e.key==='ArrowDown'?1:-1)
    rows[(next+rows.length)%rows.length].focus()
  }
  return <span className={s.period+' '+className} ref={root} onKeyDown={keys}
    onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget)) setOpen(false)}}>
    <button type="button" ref={trigger} aria-label={label} aria-haspopup="menu"
      aria-expanded={open} onClick={open?close:show}>
      <span>{selected.title || selected.label}</span> <Icon name="chevron-down" size={13}/>
    </button>
    {open && <span role="menu" aria-label={label} data-right={right} className={s.menu} data-above={above}>
      {options.map(w=><button key={w.value} type="button" data-annual={w.annual} role="menuitemradio" aria-checked={w.value===value}
        tabIndex={-1} onClick={()=>{onChange(w.value);close()}}>
        {w.icon && <Icon name={w.icon} size={14}/>}
        <span>{w.label}</span>
        {w.detail && <small>{w.detail}</small>}
        {w.value===value && <Icon name="check" size={14}/>}
      </button>)}
    </span>}
  </span>
}
