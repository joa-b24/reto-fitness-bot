import {ProgressBar} from '../../components/ui/ProgressBar'
import {Icon} from '../../components/ui/Icon'
import {dailyProgress,personalProgress,inRange,fmt} from '../profile/metrics'
import m from '../../screens/Mas.module.css'
import ui from './Goals.module.css'

export function ProgressRows({daily,personal,profile,range,onScreen,edit,expand}) {
  const days=profile.days.filter(d=>inRange(d.day,range))
  return <div className={m.list}>
    {[...daily,...personal].map(item=>{
      const key=item.key || item.id
      const daily=!!item.key
      const color=daily?'var(--lane-'+item.lane+')':'var(--accent)'
      const p=daily?dailyProgress(item,days):personalProgress(item,range)
      const binary=daily && (item.style==='binary'||['sesion_exterior','foto','sin_azucar'].includes(key))
      const subtitle=binary?'Días cumplidos':daily?'Promedio':item.kind==='cumulative'?'Acumulado':'Último avance'
      return <div key={key} className={m.metaRow+' '+ui.goalRow}>
        <span className={m.metaDot} style={{background:color}}/>
        <button className={m.metaBody} type="button" aria-label={'Historial de '+item.name}
          onClick={()=>onScreen('insights',{key,range})}>
          <span className={m.metaTop}>
            <span className={m.metaHabito}>{item.name}</span>
            <span className={m.metaTarget}>{binary?'Sí / No':<>Meta {daily?(item.direction==='-'?'≤ ':'≥ '):''}{fmt(item.target)} {item.unit}</>}</span>
          </span>
          <ProgressBar value={p.percentage} color={color}/>
          <span className={m.metaVals}>
            <span className={m.metaVal} style={{color}}>{binary && p.count ? Math.round(p.current*p.count)+' de '+p.count : fmt(p.current)} {p.current!=null && !binary && item.unit}</span>
            <span className={m.metaValLabel}>{p.count?subtitle+' · '+p.percentage+'%':'Sin registros'}</span>
          </span>
        </button>
        <span className={m.metaPts}>{item.points?fmt(item.points)+' pts':'Sin puntos'}</span>
        {daily ? <button type="button" title="Editar" aria-label={'Editar meta de '+item.name} onClick={()=>edit(item)}>
          <Icon name="edit" size={15}/></button> :
          <button type="button" aria-label={'Gestionar '+item.name} title="Registrar avance o editar" onClick={()=>expand(item.id)}>
            <Icon name="plus" size={15}/></button>}
      </div>
    })}
  </div>
}
