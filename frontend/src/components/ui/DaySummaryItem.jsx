import { Icon } from './Icon'
import styles from '../../screens/Registro.module.css'

export function SummaryItem({ icon, color, label, value, done }) {
  return (
    <div className={styles.summaryItem}>
      <div
        className={styles.summaryIcon}
        style={done
          ? { background: `color-mix(in srgb, ${color} 16%, transparent)`, color, border: 'none' }
          : {}
        }
      >
        <Icon name={icon} size={14} color={done ? color : 'var(--text-3)'} />
      </div>
      <span className={`${styles.summaryLabel} ${done ? styles.summaryLabelDone : ''}`}>{label}</span>
      <span className={`${styles.summaryVal} mono`}>{value}</span>
    </div>
  )
}
