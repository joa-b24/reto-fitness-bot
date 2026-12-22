import {useRef,useState} from 'react'
import {Icon} from './ui/Icon'
import s from './PhotoViewer.module.css'

export function PhotoViewer({src,alt,className}) {
  const dialog=useRef(null)
  const [zoom,setZoom]=useState(1)
  const [open,setOpen]=useState(false)
  return <>
    <button type="button" className={s.preview} aria-label={'Ampliar '+alt}
      onClick={()=>{setZoom(1);setOpen(true);dialog.current.showModal()}}>
      <img className={className} src={src} alt={alt} loading="lazy" decoding="async"/>
    </button>
    <dialog ref={dialog} className={s.viewer} aria-label={alt} onClose={()=>setOpen(false)}
      onClick={e=>{if(e.target===dialog.current) dialog.current.close()}}>
      <div className={s.tools}>
        <button type="button" aria-label="Reducir" disabled={zoom<=1} onClick={()=>setZoom(zoom-.5)}>−</button>
        <button type="button" aria-label="Restaurar tamaño" onClick={()=>setZoom(1)}>{zoom*100}%</button>
        <button type="button" aria-label="Ampliar" disabled={zoom>=4} onClick={()=>setZoom(zoom+.5)}>+</button>
        <a href={src} download="FitQuest.webp" aria-label="Descargar foto"><Icon name="download" size={18}/> Descargar</a>
        <button type="button" aria-label="Cerrar foto" onClick={()=>dialog.current.close()}>×</button>
      </div>
      <div className={s.canvas}>{open && <img src={src} alt={alt} style={{width:zoom*100+'%',height:zoom*100+'%'}}/>}</div>
    </dialog>
  </>
}
