import { useCallback, useEffect, useRef } from 'react'
import styles from './SliderInput.module.css'

export function SliderInput({ value, min = 0, max = 100, step = 1, onChange, suffix, color = 'var(--accent)', name, label, integer, required, scale = max, inputMin = min }) {
  const end = Math.min(max, Math.max(scale, Math.ceil((value ?? min) / step) * step))
  const pct = Math.min(100, Math.max(0, ((Number(value ?? min) - min) / (end - min)) * 100))
  const wrap = useRef(null)
  const move = useCallback(direction => {
    const n = Number(value ?? min) + direction * step
    onChange(Math.min(max, Math.max(inputMin, Number(n.toFixed(4)))))
  }, [value, min, max, inputMin, step, onChange])
  useEffect(() => {
    const node = wrap.current
    function wheel(event) {
      if (!name || !event.deltaY || !node.contains(document.activeElement) ||
          document.activeElement.matches(':disabled') || event.ctrlKey) return
      event.preventDefault()
      move(-Math.sign(event.deltaY))
    }
    node.addEventListener('wheel', wheel, { passive: false })
    return () => node.removeEventListener('wheel', wheel)
  }, [name, move])

  return (
    <div className={styles.wrap} ref={wrap}>
      <input
        type="range"
        aria-label={label && label + ' · deslizador'}
        min={min} max={end} step={step}
        value={value ?? min}
        onChange={(e) => onChange(Math.max(inputMin, e.target.valueAsNumber))}
        className={styles.slider}
        style={{
          '--s-color': color,
          '--s-pct':   `${pct}%`,
        }}
      />
      <div className={`${styles.val} mono`}>
        {name ? <input className={styles.inline} aria-label={label} type="number"
          name={name} value={value ?? ''} min={inputMin} max={max} step={integer ? 1 : 'any'}
          required={required} inputMode={integer ? 'numeric' : 'decimal'} placeholder="—"
          onFocus={e => e.target.select()}
          onKeyDown={e => {
            if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
              e.preventDefault()
              move(e.key === 'ArrowUp' ? 1 : -1)
            }
          }}
          onChange={e => onChange(e.target.value === '' ? null : e.target.valueAsNumber)}
        /> : value}
        {suffix && <span className={styles.suffix}>{suffix}</span>}
      </div>
    </div>
  )
}
