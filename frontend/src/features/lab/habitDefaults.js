import defaults from '../../config/habitsConfig.json'

export const initialHabits=defaults.map((h,i)=>({key:h.key,name:h.key==='celular'?'Celular':h.label,
  unit:h.unit,icon:h.icon,category:i>=3?'Aseo':'Personal',direction:i===2?'-':'+',
  target:[50,20,3,3,1][i],style:['number','number','slider','buttons','buttons'][i],options:[]}))
