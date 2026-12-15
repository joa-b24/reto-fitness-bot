// Este archivo se añade solamente al build descartable de check_lab.py.
let step = Number(sessionStorage.step || 0)
function next(n) {
  step = n
  sessionStorage.step = n
  document.body.dataset.step = n
}
function button(label) {
  return [...document.querySelectorAll('button')].find(b => b.textContent.trim() === label && !b.disabled && b.getClientRects().length)
}
function icon(label) {
  return [...document.querySelectorAll('button[aria-label]')].find(b=>b.getAttribute('aria-label')===label && !b.disabled)
}
function click(label) {
  const target = button(label)
  if (target) { next(step+1); target.click() }
}
function input(name, value) {
  const node = document.querySelector('input[name="' + name + '"]')
  if (!node) return
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(node, value)
  node.dispatchEvent(new Event('input', {bubbles:true}))
  next(step+1)
}
const clearButton=label=>document.querySelector('[aria-label="Quitar dato de '+label+'"]')
function positions(name) {
  const value=document.querySelector('input[name="'+name+'"]')
  if (!value) return
  const bar=value.closest('div').parentElement.querySelector('[type=range]')
  const label=[...document.querySelectorAll('small')].find(n=>n.textContent.startsWith('Meta ') && n.parentElement.parentElement.contains(value))
  if (!label || !bar) return
  return [label,bar,value].map(node=>{
    const rect=node.getBoundingClientRect()
    return [rect.x,rect.width].join(',')
  }).join('|')
}
let before
function stable(name,label) {
  const value=document.querySelector('input[name="'+name+'"]')
  const clear=clearButton(label)
  return before && before===positions(name) && clear && clear.getBoundingClientRect().left>=value.getBoundingClientRect().right
}
function mealPositions() {
  return [...document.querySelectorAll('[aria-haspopup=menu]')].map(button=>{
    const rect=button.getBoundingClientRect()
    return [rect.x,rect.y-document.querySelector('main').getBoundingClientRect().y+document.querySelector('main').scrollTop,rect.width].join(',')
  }).join('|')
}
let lockColor
setInterval(() => {
  const form = document.querySelector('.dev-login form')
  if (step===0 && form && !form.querySelector('button').disabled) {
    form.elements.account.value='demo1'
    form.elements.password.value='BROWSER_FIXTURE'
    next(1)
    form.requestSubmit()
  } else if (step===1 && !document.querySelector('header')?.textContent.includes('DEMO3') && document.querySelector('[aria-label="Periodo de clasificación"]') && document.body.textContent.includes('Pretemporada 2026')) {
    if (window.innerWidth>880) {
      next(200)
      icon('Ocultar barra lateral').click()
    } else if (!icon('Ocultar barra lateral').getClientRects().length) next(201)
  }
  else if (step===200 && !document.querySelector('#main-sidebar').getClientRects().length) {
    next(201)
    icon('Mostrar barra lateral').click()
  }
  else if (step===201 && (window.innerWidth<=880 || document.querySelector('#main-sidebar').getClientRects().length)) {
    next(90)
    document.querySelector('[aria-label="Periodo de clasificación"]').click()
  }
  else if (step===90 && document.querySelectorAll('[role=menuitemradio]').length===15) {
    next(91);document.querySelectorAll('[role=menuitemradio]')[2].click()
  }
  else if (step===91 && document.body.innerText.includes('Totales de ensayo')) {
    const today=[...document.querySelectorAll('[role=button][aria-pressed]')].find(b=>b.textContent.includes('HOY'))
    if (today) {next(50);today.click()}
  }
  else if (step===50 && button('Editar registro')) {next(2);button('Editar registro').click()}
  else if (step===2) {
    before=positions('pasos')
    input('pasos','150')
  }
  else if (step===3 && stable('pasos','Pasos')) {
    const picker=document.querySelector('[aria-label="Fecha de registro"]')
    if (!picker || picker.max!==picker.value) return
    next(300)
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(picker,'2026-02-01')
    picker.dispatchEvent(new Event('input',{bubbles:true}))
  }
  else if (step===300 && document.querySelector('[name=pasos]') &&
           document.querySelector('[name=pasos]').value!=='150' && !button('Guardar registro')) click('Hoy')
  else if (step===301 && document.querySelector('[name=pasos]')?.value==='150' && button('Guardar registro')) {
    next(302)
    const day=document.querySelector('[aria-label="Fecha de registro"]').value
    fetch('/api/diary?day='+day).then(res=>res.json()).then(({version})=>
      fetch('/api/diary',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({day,user:'demo1',version,changes:{duolingo:8}})})
    ).then(res=>{if(res.ok) next(303)})
  }
  else if (step===303) click('Guardar registro')
  else if (step===304) click('Conservar mis cambios')
  else if (step===305 && button('Guardar registro')) {
    next(4)
    button('Guardar registro').click()
  }
  else if (step===4 && document.body.innerText.includes('Registro guardado')) click('Plan')
  else if (step===5 && button('Añadir entrenamiento') && document.body.textContent.includes('Fuerza y resistencia')) {
    next(82);document.querySelector('[aria-label="Semana siguiente"]').click()
  }
  else if (step===82 && button('Añadir entrenamiento') && document.body.textContent.includes('Semana seleccionada')) click('Hoy')
  else if (step===83 && button('Añadir entrenamiento') && document.body.textContent.includes('Semana actual')) {
    next(84);document.querySelector('[aria-label="Editar fase"]').click()
  }
  else if (step===84) input('title','Fase de prueba')
  else if (step===85) click('Guardar fase')
  else if (step===86 && document.body.textContent.includes('Fase de prueba') && button('Añadir entrenamiento')) {
    next(81);button('Añadir entrenamiento').click()
  }
  else if (step===81 && button('Añadir al plan')) {
    next(202)
    input('title','Sesión inicial')
  }
  else if (step===203) input('hour','0008')
  else if (step===204 && document.querySelector('[name=hour]').value==='00:08') click('Añadir al plan')
  else if (step===205 && button('Añadir entrenamiento') && document.querySelector('article[aria-label="Sesión inicial"]')) click('Añadir entrenamiento')
  else if (step===206 && button('Añadir al plan')) input('title','Segunda sesión')
  else if (step===207) click('Añadir al plan')
  else if (step===208 && button('Añadir entrenamiento') && document.querySelector('article[aria-label="Segunda sesión"]')) {
    const edit=document.querySelector('article[aria-label="Segunda sesión"] [aria-label="Editar entrenamiento"]')
    if (document.querySelectorAll('article [aria-label="Editar entrenamiento"]').length<2 || !edit?.matches(':enabled')) return
    edit.scrollIntoView({block:'center',behavior:'instant'})
    next(209)
  }
  else if (step===209) {
    const edit=document.querySelector('article[aria-label="Segunda sesión"] [aria-label="Editar entrenamiento"]')
    const box=edit.getBoundingClientRect()
    const hit=document.elementFromPoint(box.left+box.width/2,box.top+box.height/2)?.closest('button')
    if (hit===edit && getComputedStyle(edit.parentElement).opacity==='1') {next(210); hit.click()}
  }
  else if (step===210 && document.querySelector('[name=title]')?.value==='Segunda sesión') input('title','Segunda editada')
  else if (step===211) click('Guardar cambios')
  else if (step===212 && !icon('Editar Sesión inicial · 00:08') && icon('Editar entrenamiento')?.matches(':enabled') && document.querySelector('article[aria-label="Segunda editada"]') &&
    document.querySelector('article[aria-label="Sesión inicial"]')?.textContent.includes('00:08')) {
    next(213)
    document.querySelector('article[aria-label="Sesión inicial"] [aria-label="Editar entrenamiento"]').click()
  }
  else if (step===213 && document.querySelector('[name=hour]')?.value==='00:08') click('Cancelar')
  else if (step===214 && !button('Guardar cambios')) {
    next(215)
    document.querySelector('article[aria-label="Segunda editada"] button:not([aria-label])').click()
  }
  else if (step===215 && !button('Mover sesión')) click('Mañana')
  else if (step===216) click('Mover sesión')
  else if (step===217 && !button('Mover sesión') && !document.querySelector('article[aria-label="Sesión inicial"]') &&
    document.querySelector('article[aria-label="Segunda editada"]')) {
    next(6)
    button('Hoy').click()
  }
  else if (step===6 && button('Añadir entrenamiento') && document.querySelector('article[aria-label="Sesión inicial"]')) click('Registro')
  else if (step===7 && document.querySelector('input[name="pasos"]')?.value==='150' &&
    button('Sesión libre') && !icon('Seleccionar') && !icon('Al aire libre') && !button('Guardar sesión')) {
    next(119)
    button('Sesión libre').click()
  }
  else if (step===119 && button('Guardar sesión') && !icon('Al aire libre')) {
    const plan=document.querySelector('[data-session=planned]')
    if (plan && !plan.textContent.includes('#')) {next(120); plan.click()}
  }
  else if (step===120 && button('Completar sesión') && !icon('Al aire libre')) {
    next(122)
    button('+ Notas').click()
  }
  else if (step===122 && document.querySelector('textarea[aria-label="Notas"]')) input('km','2.5')
  else if (step===123 && button('Fuerza')) {next(9);button('Fuerza').click()}
  else if (step===9) click('Guardar sustitución')
  else if (step===10 && icon('Anular ejecución')?.closest('li')?.innerText.includes('Sustituida') &&
    document.querySelectorAll('button[aria-label="Al aire libre"]').length===1) {
    next(150)
    icon('Al aire libre').click()
  }
  else if (step===150 && icon('Al aire libre')?.ariaPressed==='true') {
    next(151)
    document.querySelector('[data-session=workout]').click()
  }
  else if (step===151 && document.querySelector('[name=km]')?.value==='2.5' && !button('Guardar cambios')) {
    before=document.querySelector('[name=minutes]').value
    input('minutes','53')
  }
  else if (step===152 && button('Guardar cambios')) input('minutes',before)
  else if (step===153 && !button('Guardar cambios')) input('minutes','53')
  else if (step===154) click('Guardar cambios')
  else if (step===155 && document.querySelector('[data-session=workout]')?.textContent.includes('53 min') &&
    !document.querySelector('[name=minutes]') && icon('Al aire libre')?.ariaPressed==='true') {
    next(156)
    button('Sesión libre').click()
  }
  else if (step===156 && button('Guardar sesión') && document.querySelector('[name=km]')?.value==='') input('minutes','27')
  else if (step===157) click('Guardar sesión')
  else if (step===158 && document.querySelectorAll('[data-session=workout]').length===2 && !button('Guardar sesión')) {
    const free=[...document.querySelectorAll('[data-session=workout]')].find(b=>b.textContent.includes('Libre'))
    if (free && free.textContent.includes('27 min')) {next(159);free.click()}
  }
  else if (step===159 && document.querySelector('[name=minutes]')?.value==='27' && !button('Guardar cambios')) input('minutes','31')
  else if (step===160) click('Guardar cambios')
  else if (step===161 && document.querySelectorAll('[data-session=workout]').length===2 &&
    document.querySelector('[aria-label="Sesiones del día"]')?.textContent.includes('31 min') && icon('Omitir')) {
    next(162)
    icon('Omitir').click()
  }
  else if (step===162 && icon('Deshacer omisión')?.closest('li')?.querySelector('small')?.textContent==='Omitida' &&
    document.querySelectorAll('[aria-label="Al aire libre"]').length===2) {
    next(163)
    icon('Deshacer omisión').click()
  }
  else if (step===163 && !icon('Deshacer omisión') && icon('Omitir')) {
    next(11)
    button('Salud').click()
  }
  else if (step===11 && document.querySelector('input[name="peso"]') &&
    document.querySelector('input[name=cintura]')) {
    next(170)
    document.querySelector('details summary').click()
  }
  else if (step===170 && document.querySelector('[name=bodyFat]') && document.querySelector('[name=bone]') &&
           document.querySelector('[name=obesity]')) input('bodyFat','15.7')
  else if (step===171 && clearButton('Grasa corporal')) {
    next(172)
    clearButton('Grasa corporal').click()
  }
  else if (step===172 && document.querySelector('[name=bodyFat]').value==='') input('bone','2.5')
  else if (step===173) input('obesity','Prueba')
  else if (step===174) {
    next(40)
    button('Nutrición').click()
  }
  else if (step===40 && positions('alimentacion')) {
    before=positions('alimentacion')
    next(100)
    input('alimentacion','0')
  }
  else if (step===101 && stable('alimentacion','Alimentación limpia')) {
    next(102)
    clearButton('Alimentación limpia').click()
  }
  else if (step===102 && !clearButton('Alimentación limpia') && before===positions('alimentacion')) {
    before=positions('agua')
    next(40)
    input('agua','5.1')
  }
  else if (step===41 && stable('agua','Agua') && !button('Guardar registro') && document.querySelector('[role=alert]')) input('agua','4.8')
  else if (step===42) {
    const water = document.querySelector('[name=agua]')
    water.focus()
    next(43)
    water.dispatchEvent(new WheelEvent('wheel',{deltaY:-100,bubbles:true,cancelable:true}))
  }
  else if (step===43 && document.querySelector('[name=agua]').value==='4.9') {
    next(44)
    document.querySelector('[name=agua]').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}))
  }
  else if (step===44 && document.querySelector('[name=agua]').value==='5' && document.querySelectorAll('[aria-haspopup=menu]').length===6) {
    if (window.innerWidth<650) document.querySelector('main').style.maxWidth='390px'
    next(130)
    icon('Sin azúcar refinada').click()
  }
  else if (step===130 && icon('Sin azúcar refinada').ariaPressed==='true') {
    next(136)
    document.querySelectorAll('[aria-haspopup=menu]')[1].click()
  }
  else if (step===136 && document.querySelector('[role=menu]')) {
    const main=document.querySelector('main')
    const rect=document.querySelector('[role=menu]').getBoundingClientRect()
    if (rect.right>main.getBoundingClientRect().right+1 || rect.left<0 || main.scrollLeft) return
    main.style.maxWidth=''
    next(131)
    document.querySelector('[aria-haspopup=menu]').click()
  }
  else if (step===131 && document.querySelectorAll('[role=menuitemradio]').length>2) {
    before=mealPositions()
    next(60)
    document.querySelectorAll('[role=menuitemradio]')[2].click()
  }
  else if (step===60 && before===mealPositions() && document.body.innerText.includes('1 / 5') && !document.body.innerText.includes('1 / 5+')) {
    next(61)
    document.querySelectorAll('button[aria-label^="Marcar "]')[1].click()
  }
  else if (step===61 && before===mealPositions() && document.body.innerText.includes('2 / 5') &&
    !document.querySelector('[name=energy]') && Number(document.querySelector('[data-total=protein]')?.textContent)>0) {
    lockColor=getComputedStyle(icon('Editar totales')).color
    next(132)
    icon('Editar totales').click()
  }
  else if (step===132 && icon('Bloquear totales') && getComputedStyle(icon('Bloquear totales')).color!==lockColor) input('energy','42')
  else if (step===133 && document.querySelector('[name=energy]').value==='42') {
    next(175)
    icon('Bloquear totales').click()
  }
  else if (step===175 && !document.querySelector('[name=energy]') && !icon('Restaurar Calorías') &&
           document.querySelector('[data-total=energy]')?.textContent==='42') {
    next(176)
    icon('Editar totales').click()
  }
  else if (step===176 && icon('Restaurar Calorías')) {
    next(134)
    icon('Restaurar Calorías').click()
  }
  else if (step===134 && Number(document.querySelector('[name=energy]').value)>42) {
    next(135)
    document.querySelector('details summary').click()
  }
  else if (step===135) {
    next(61)
    input('extra-energy','40')
  }
  else if (step===62) input('extra-protein','5')
  else if (step===63 && button('Guardar registro')) {next(45);button('Guardar registro').click()}
  else if (step===45 && document.body.innerText.includes('Registro guardado')) {
    next(70)
    button('Hábitos').click()
  }
  else if (step===70) {
    next(140)
    input('lectura','10')
  }
  else if (step===141 && document.querySelector('[title="Registrado"] svg circle') &&
    !button('+ Nuevo hábito') && !button('Configurar hábitos')) {
    const group=[...document.querySelectorAll('h3')].find(h=>h.textContent==='Aseo')?.nextElementSibling
    if (!group || group.children.length!==2 || (group.clientWidth>=300 && group.firstChild.offsetTop!==group.lastChild.offsetTop) || Math.abs(group.firstChild.offsetWidth-group.lastChild.offsetWidth)>1 ||
      group.lastChild.getBoundingClientRect().right<group.getBoundingClientRect().right-1) return
    next(180)
    button('Más').click()
  }
  else if (step===180) click('Metas')
  else if (step===181 && button('+ Nuevo hábito')) click('Configurar hábitos')
  else if (step===182 && document.body.innerText.includes('Guarda o descarta el registro')) {
    next(71)
    button('+ Nuevo hábito').click()
  }
  else if (step===71) input('name','Prueba múltiple')
  else if (step===72) input('category','Salud')
  else if (step===73) {
    const style=document.querySelector('select[name=style]')
    style.value='multi'
    style.dispatchEvent(new Event('change',{bubbles:true}))
    next(142)
  }
  else if (step===142 && document.querySelector('[name=options]')) {
    next(183)
    input('options','Opción A, Opción B')
  }
  else if (step===184 && document.querySelector('[name=options]')) click('Guardar hábito')
  else if (step===185 && !document.querySelector('[name=options]') && button('Configurar hábitos')) click('Registro')
  else if (step===186 && button('Hábitos')) click('Hábitos')
  else if (step===187 && document.querySelector('[name=lectura]')?.value==='10' && button('Opción A')) {
    const group=[...document.querySelectorAll('h3')].find(h=>h.textContent==='Salud')?.nextElementSibling
    if (!group || Math.abs(group.firstChild.offsetWidth-group.offsetWidth)>1) return
    next(75)
    button('Opción A').click()
  }
  else if (step===75) input('lectura','25')
  else if (step===76) click('Descanso')
  else if (step===77 && !button('+ Registrar sueño') && document.querySelector('[name=sueño]')?.value==='') input('sueño','7.5')
  else if (step===78 && document.querySelector('[name=calidad_sueño]')?.value==='') {
    next(109)
    input('calidad_sueño','7')
  }
  else if (step===110) {
    input('siesta','15')
  }
  else if (step===111) click('Bien')
  else if (step===112 && clearButton('Mood del día')) {
    next(113)
    clearButton('Mood del día').click()
  }
  else if (step===113 && !clearButton('Mood del día') && clearButton('Horas y calidad del sueño')) {
    next(114)
    clearButton('Horas y calidad del sueño').click()
  }
  else if (step===114 && document.querySelector('[name=sueño]')?.value==='' && !document.querySelector('[name="calidad_sueño"]') &&
           document.querySelector('[name=siesta]').value==='15') {
    next(115)
    clearButton('Siesta').click()
  }
  else if (step===115 && !clearButton('Siesta')) input('sueño','7.5')
  else if (step===116 && button('Guardar registro')) {next(79);button('Guardar registro').click()}
  else if (step===79 && document.body.innerText.includes('Registro guardado')) {
    next(12)
    button('Plan').click()
  }
  else if (step===12) click('Nutrición')
  else if (step===13 && document.querySelectorAll('[data-meal=week]').length===42) {
    const calendar=document.querySelector('[aria-label="Calendario de comidas"]')
    if(calendar.scrollWidth>calendar.clientWidth+1 || calendar.getBoundingClientRect().right>innerWidth+1) return
    const cell=[...calendar.querySelectorAll('[data-meal]')].find(b=>b.getClientRects().length)
    next(260)
    cell.click()
  }
  else if (step===260 && document.querySelector('dialog[open] [data-recipe]')) {
    next(14)
    document.querySelector('dialog[open] [data-recipe]').click()
  }
  else if (step===14 && document.body.innerText.includes('Cambios guardados')) click('Compras')
  else if (step===15 && document.body.innerText.includes('Comprar')) click('Más')
  else if (step===16 && document.querySelectorAll('ol[aria-label="Bingo"] button').length===16) {
    const tiles = document.querySelectorAll('ol[aria-label="Bingo"] button')
    const n = document.querySelectorAll('ol[aria-label="Bingo"] [aria-pressed=true]').length
    if (n<4) tiles[n*5].click()
    else if (button('Registrar bingo')) { next(270); button('Registrar bingo').click() }
  }
  else if (step===270 && document.body.textContent.includes('Línea completada')) {
    next(17)
    button('Metas').click()
  }
  else if (step===17 && button('Configurar hábitos')) {
    next(190)
    button('Configurar hábitos').click()
  }
  else if (step===190 && button('Prueba múltiple')) click('Prueba múltiple')
  else if (step===191 && document.querySelector('[name=category]')?.value==='Salud') {
    next(230)
    input('points','93')
  }
  else if (step===231 && !button('Guardar hábito') && document.querySelector('[role=alert]')) input('points','92')
  else if (step===232) click('Guardar hábito')
  else if (step===233 && document.body.textContent.includes('100 / 100 pts') && !document.querySelector('[name=points]')) {
    next(192)
  }
  else if (step===192 && button('+ Nueva meta')) {
    next(18)
    button('+ Nueva meta').click()
  }
  else if (step===18) input('name','Meta de ensayo')
  else if (step===19) input('target','100')
  else if (step===20) click('Guardar meta')
  else if (step===21 && document.body.innerText.includes('Meta de ensayo')) input('value','20')
  else if (step===22) click('Registrar avance')
  else if (step===23 && document.body.innerText.includes('20%')) {
    next(220)
    button('Logros').click()
  }
  else if (step===220 && document.body.innerText.includes('Primer paso') && document.body.innerText.includes('Mes en movimiento') &&
    document.body.textContent.includes('Por obtener') && document.body.textContent.includes('Obtenidos')) click('Timeline')
  else if (step===221 && document.body.innerText.includes('Mitad del recorrido') && document.body.innerText.includes('AHORA') &&
    document.body.innerText.includes('Cierre del reto')) {
    next(24)
    button('75 Hard').click()
  }
  else if (step===24 && document.body.innerText.includes('Mejor racha')) click('Perfil')
  else if (step===25 && button('Estadísticas') && document.querySelector('details summary')) {
    const report=[...document.querySelectorAll('details')].find(x=>x.querySelector('summary')?.textContent==='Preparar reporte')
    if (!report || report.querySelector('button:not(:disabled)')) return
    report.open=true
    report.querySelector('input').click()
    next(261)
  }
  else if (step===261 && button('Descargar reporte') && document.querySelector('pre')?.textContent.includes('Puntos')) {
    next(262)
    button('Estadísticas').click()
  }
  else if (step===262 && button('Media móvil · 7 días')) {
    next(240)
    button('Media móvil · 7 días').click()
  }
  else if (step===240 && button('Media móvil · 7 días')?.getAttribute('aria-pressed')==='true' && document.body.textContent.includes('Entrenamientos')) click('Puntos')
  else if (step===241 && document.querySelector('[aria-label="Cambios de ganadora"]') && document.body.textContent.includes('Movimientos')) click('Configuración')
  else if (step===242 && button('Guardar preferencias')) click('Guardar preferencias')
  else if (step===243 && document.body.textContent.includes('Preferencias guardadas')) click('Salud')
  else if (step===244 && document.body.innerText.includes('Cintura')) {next(245);button('Más').click()}
  else if (step===245) click('Metas')
  else if (step===246 && icon('Historial de Meta de ensayo')) {
    next(247)
    icon('Historial de Meta de ensayo').click()
  }
  else if (step===247 && document.body.textContent.includes('registros · Meta de ensayo')) {
    next(26)
    button('Visión').click()
  }
  else if (step===26 && document.body.innerText.includes('metas de texto')) { next(27); location.reload() }
  else if (step===27) click('Salir')
  else if (step===28 && form && !form.querySelector('button').disabled) {
    form.elements.account.value='admin'
    form.elements.password.value='BROWSER_ADMIN'
    next(29)
    form.requestSubmit()
  }
  else if (step===29 && document.querySelectorAll('header [aria-current=true]').length===1 &&
    document.querySelector('header')?.textContent.includes('DEMO3') && button('Salir')) {
    next(35)
    button('Registro').click()
  }
  else if (step===35 && document.querySelector('[name=pasos]') && document.querySelector('[name=pasos]').value!=='150') {
    next(30)
    document.querySelector('header [aria-label="Cambiar a DEMO1"]').click()
  }
  else if (step===30 && document.querySelector('dialog[open] form')) {
    next(31)
    const unlock=document.querySelector('dialog form')
    unlock.elements.password.value='BROWSER_FIXTURE'
    unlock.requestSubmit()
  }
  else if (step===31 && document.querySelector('[name=pasos]')?.value==='150' && document.querySelector('header [aria-current=true]')?.textContent.includes('DEMO1')) {
    next(32)
    document.querySelector('header [aria-label="Cambiar a ADMIN"]').click()
  }
  else if (step===32 && document.querySelector('[name=pasos]') && document.querySelector('[name=pasos]').value!=='150' && document.querySelector('header [aria-current=true]')?.textContent.includes('ADMIN')) {
    next(33)
    document.querySelector('header [aria-label="Cambiar a DEMO1"]').click()
  }
  else if (step===33 && document.querySelector('header [aria-current=true]')?.textContent.includes('DEMO1')) {
    next(34)
    document.body.append('LAB_PASS')
  }
},250)
