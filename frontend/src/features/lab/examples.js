import {localDay} from './drafts'
import {offset} from '../nutrition/planner'

// Solo presentación. Las fechas de ejemplo se anclan al día del laboratorio.
const badges = [
  ['Primer paso','Registra tu primer día.','star','#ffb951','Constancia',14],
  ['En movimiento','Completa cinco entrenamientos.','dumbbell','#f58a67','Actividad',10],
  ['Semana de lectura','Lee durante siete días seguidos.','book-open','#aa90ff','Hábitos',6],
  ['Al aire libre','Completa tres sesiones al exterior.','sun','#ffc35c','Actividad',3],
  ['Menú completo','Registra todas tus comidas del día.','utensils','#6ad4a5','Nutrición',1],
  ['Ritmo constante','Mantén una racha de catorce días.','flame','#ff9264','Constancia'],
  ['Kilómetros juntos','Acumula 50 km de entrenamiento.','footprints','#ff9370','Actividad'],
  ['Buenas noches','Cumple tu objetivo de descanso siete días seguidos.','moon','#72bafc','Descanso'],
  ['Cada gota cuenta','Cumple tu meta de agua diez días.','droplet','#76cbff','Nutrición'],
  ['Mes en movimiento','Completa veinte sesiones en un mes.','trophy','#ffd06b','Actividad'],
]

const milestones = [
  [1,'Salida','Define tus metas de la primera fase.','flag'],
  [3,'Primer balance','Revisa qué hábitos te ha costado mantener.','book-open'],
  [5,'Cambio de ritmo','Ajusta el plan de entrenamiento.','dumbbell'],
  [7,'Mitad del recorrido','Compara tus avances con el punto de partida.','target'],
  [9,'Reto compartido','Elige un reto para hacer en equipo.','award'],
  [12,'Último tramo','Revisa las metas pendientes.','flame'],
  [16,'Cierre del reto','Celebra tus logros y guarda los resultados.','trophy'],
]

export function previewExamples(today=localDay()) {
  const week=7
  const start=offset(today,-((new Date(today).getUTCDay()+6)%7)-7*(week-1))
  return {
    week,
    checkpoints:milestones.map(([semana,titulo,corto,icono])=>({
      semana,titulo,corto,icono,fecha:offset(start,7*(semana-1)),
    })),
    achievements:badges.map(([titulo,descripcion,icono,color,categoria,days],i)=>({
      id:'preview-'+i,titulo,descripcion,icono,color,categoria:categoria+' · Ejemplo',
      completado:days!=null,fecha_completado:days==null?null:offset(today,-days),
    })),
  }
}
