import { ChevronDown, ChevronUp } from 'lucide-react'
import { cn } from '@/lib/utils'

// Places moved in the latest leaderboard update (from useRankAnimation): >0 climbed, <0 dropped, Infinity new
export function RankChange({
  delta,
  className,
}: {
  delta: number | undefined
  className?: string
}) {
  if (delta === undefined || delta === 0) return null

  const base = cn(
    'inline-flex items-center gap-0.5 rounded-md px-1.5 py-0.5 text-xs font-bold leading-none animate-in fade-in zoom-in-50 duration-300',
    className,
  )

  if (delta === Number.POSITIVE_INFINITY) {
    return (
      <span className={cn(base, 'bg-primary text-primary-foreground')}>
        NEW
      </span>
    )
  }

  const climbed = delta > 0
  const Icon = climbed ? ChevronUp : ChevronDown
  return (
    <span
      className={cn(
        base,
        climbed
          ? 'bg-green-500/15 text-green-600 dark:text-green-400'
          : 'bg-red-500/15 text-red-600 dark:text-red-400',
      )}
      title={`${climbed ? 'Up' : 'Down'} ${Math.abs(delta)}`}
    >
      <Icon className="size-3.5" strokeWidth={3} />
      {Math.abs(delta)}
    </span>
  )
}
