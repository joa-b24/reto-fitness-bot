// Solo se inyecta en una copia temporal del cliente durante la prueba.
const resuming = sessionStorage.getItem('test-reload') === 'yes'
let loginShown = false
if (resuming) {
  new MutationObserver(() => {
    if (document.querySelector('[name=account]')) loginShown = true
  }).observe(document.body, {subtree:true, childList:true})
}
async function smoke() {
  const pause = () => new Promise(resolve=>setTimeout(resolve,100))
  const body = document.body
  const button = text => [...document.querySelectorAll('button')].find(el=>el.innerText.trim()===text && el.offsetWidth)
  const wait = async (name,check) => {
    body.dataset.step=name
    for(let i=0;i<90;i++) {
      if(check()) return
      await pause()
    }
    throw Error(name)
  }
  if (!sessionStorage.getItem('tested-recovery')) {
    await wait('recuperacion',()=>document.querySelector('[name=confirmation]'))
    if (location.hash || document.querySelector('[name=account]')) throw Error('Revisar enlace')
    const value = crypto.randomUUID()
    document.querySelector('[name=password]').value = value
    document.querySelector('[name=confirmation]').value = value+'x'
    button('Guardar contraseña').click()
    await wait('diferentes',()=>body.innerText.includes('no coinciden'))
    document.querySelector('[name=confirmation]').value = value
    button('Guardar contraseña').click()
    await wait('guardada',()=>body.innerText.includes('Contraseña guardada'))
    sessionStorage.setItem('tested-recovery','yes')
    document.querySelector('.dev-login a').click()
    return
  }
  if (!resuming) {
    await wait('login',()=>document.querySelector('[name=account]'))
    document.querySelector('[name=account]').value='alias1'
    document.querySelector('[name=password]').value='fixture'
    button('Entrar').click()
    await wait('inicio',()=>button('Inicio'))
    sessionStorage.setItem('test-reload','yes')
    location.reload()
    return
  }
  await wait('recarga',()=>button('Inicio'))
  if (loginShown) throw Error('Formulario visible al restaurar sesión')
  await wait('aviso',()=>document.querySelector('.storage-notice[role=alert]')?.innerText.includes('10 %'))
  for(const label of ['Inicio','Registro','Visión','Plan','Nutrición','Objetivos','Perfil','Más']) {
    await wait(label,()=>button(label))
    button(label).click()
    for(let i=0;i<12;i++) await pause()
    if(!body.innerText || /fictici|ensayo|fitquest-dev|Laboratorio local|demo1|Google Sheet|Ejemplo fijo|Cuenta de prueba/i.test(body.innerText))
      throw Error('Revisar interfaz')
  }
  body.dataset.step='RELEASE_PASS'
}
window.addEventListener('load',smoke)
