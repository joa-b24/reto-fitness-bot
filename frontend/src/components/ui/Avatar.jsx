import styles from './Avatar.module.css'

export function Avatar({ initials = '?', size = 32, accent }) {
  return (
    <div
      className={styles.avatar}
      style={{
        width: size,
        height: size,
        fontSize: size * 0.36,
        ...(accent
          ? {
              background: `linear-gradient(135deg, color-mix(in srgb, ${accent} 27%, transparent), color-mix(in srgb, ${accent} 9%, transparent))`,
              color: accent,
              border: `1px solid color-mix(in srgb, ${accent} 27%, transparent)`,
            }
          : {}),
      }}
    >
      {initials}
    </div>
  )
}
