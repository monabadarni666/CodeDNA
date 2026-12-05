import type { RiskLevel, Severity } from '../lib/types'
export default function StatusBadge({ level }: { level: RiskLevel | Severity }) {
  return <span className={`risk-badge risk-${level}`}>{level.toUpperCase()}</span>
}
