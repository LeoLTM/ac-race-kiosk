import { cn } from '@/lib/utils'

// Rev counter whose needle sweeps up and down. Only the needle moves, and it turns around the
// dial's exact centre (50,50), so the gauge itself stays still instead of wobbling like a spun icon.
const START_ANGLE = 135 // degrees, 0 = 3 o'clock, clockwise
const SWEEP = 270
const TICKS = 9

function polar(angleDeg: number, radius: number) {
  const rad = (angleDeg * Math.PI) / 180
  return { x: 50 + radius * Math.cos(rad), y: 50 + radius * Math.sin(rad) }
}

const arcStart = polar(START_ANGLE, 42)
const arcEnd = polar(START_ANGLE + SWEEP, 42)
const redlineStart = polar(START_ANGLE + SWEEP * 0.78, 42)

const ticks = Array.from({ length: TICKS }, (_, i) => {
  const angle = START_ANGLE + (SWEEP * i) / (TICKS - 1)
  return { angle, from: polar(angle, 33), to: polar(angle, 38) }
})

export function TachLoader({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 100 100"
      role="img"
      aria-label="Loading"
      className={cn('text-primary', className)}
    >
      <path
        d={`M ${arcStart.x} ${arcStart.y} A 42 42 0 1 1 ${arcEnd.x} ${arcEnd.y}`}
        fill="none"
        stroke="currentColor"
        strokeOpacity={0.25}
        strokeWidth={6}
        strokeLinecap="round"
      />
      <path
        d={`M ${redlineStart.x} ${redlineStart.y} A 42 42 0 0 1 ${arcEnd.x} ${arcEnd.y}`}
        fill="none"
        stroke="currentColor"
        strokeWidth={6}
        strokeLinecap="round"
      />
      {ticks.map((tick) => (
        <line
          key={tick.angle}
          x1={tick.from.x}
          y1={tick.from.y}
          x2={tick.to.x}
          y2={tick.to.y}
          stroke="currentColor"
          strokeOpacity={0.5}
          strokeWidth={2}
          strokeLinecap="round"
        />
      ))}
      {/* Drawn pointing at the start of the scale; the animation turns it through the 270° sweep */}
      <g className="tach-needle">
        <line
          x1={50}
          y1={50}
          x2={polar(START_ANGLE, 34).x}
          y2={polar(START_ANGLE, 34).y}
          stroke="currentColor"
          strokeWidth={4}
          strokeLinecap="round"
        />
      </g>
      <circle cx={50} cy={50} r={6} fill="currentColor" />
    </svg>
  )
}
