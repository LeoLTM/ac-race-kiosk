import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from 'react'

interface RankedItem {
  key: string
  rank: number
}

// How long the ▲/▼ badge stays next to a driver who moved
const MOVE_BADGE_MS = 6_000
const SLIDE_MS = 900
const EASING = 'cubic-bezier(0.22, 1, 0.36, 1)'
const CLIMB_COLOR = 'rgb(34 197 94 / 0.3)'
const DROP_COLOR = 'rgb(239 68 68 / 0.22)'

function prefersReducedMotion() {
  return (
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

/**
 * Animates a ranked list when it re-sorts: rows slide from their old to their new place (FLIP),
 * climbers flash green and fallers red, and new rows fade in. Also returns how many places each
 * driver moved in the last update (positive = climbed), for a short-lived ▲/▼ badge.
 *
 * Attach `rowRef(key)` to each row. Rows are measured by offsetTop, so give the list container
 * `position: relative` (tables are offset parents already). Changing `resetKey` (e.g. another
 * track or period) shows the new list without animating it.
 */
export function useRankAnimation(
  items: ReadonlyArray<RankedItem>,
  resetKey = '',
) {
  const nodes = useRef(new Map<string, HTMLElement>())
  const refCallbacks = useRef(
    new Map<string, (el: HTMLElement | null) => void>(),
  )
  const previous = useRef<{
    resetKey: string
    tops: Map<string, number>
    ranks: Map<string, number>
  } | null>(null)
  const [moves, setMoves] = useState<ReadonlyMap<string, number>>(new Map())

  const rowRef = useCallback((key: string) => {
    let callback = refCallbacks.current.get(key)
    if (!callback) {
      callback = (el) => {
        if (el) nodes.current.set(key, el)
        else nodes.current.delete(key)
      }
      refCallbacks.current.set(key, callback)
    }
    return callback
  }, [])

  const signature = items.map((item) => `${item.key}:${item.rank}`).join('|')

  // Runs before paint, so rows never show at their new place un-animated
  // biome-ignore lint/correctness/useExhaustiveDependencies: re-runs only when the order or ranks change
  useLayoutEffect(() => {
    const tops = new Map<string, number>()
    for (const [key, el] of nodes.current) tops.set(key, el.offsetTop)
    const ranks = new Map(items.map((item) => [item.key, item.rank]))

    const prev = previous.current
    previous.current = { resetKey, tops, ranks }
    // Nothing to compare against: first render, a different list, or the list was empty (loading)
    if (!prev || prev.resetKey !== resetKey || prev.ranks.size === 0) {
      setMoves((current) => (current.size ? new Map() : current))
      return
    }

    const newMoves = new Map<string, number>()
    for (const [key, rank] of ranks) {
      const oldRank = prev.ranks.get(key)
      if (oldRank === undefined) newMoves.set(key, Number.POSITIVE_INFINITY)
      else if (oldRank !== rank) newMoves.set(key, oldRank - rank)
    }
    setMoves(newMoves)

    const animateMotion = !prefersReducedMotion()
    for (const [key, el] of nodes.current) {
      // jsdom and very old browsers have no Web Animations API
      if (typeof el.animate !== 'function') continue
      const oldTop = prev.tops.get(key)
      const newTop = tops.get(key) ?? 0
      const moved = newMoves.get(key)

      if (oldTop === undefined) {
        el.animate(
          animateMotion
            ? [
                { opacity: 0, transform: 'translateX(-24px)' },
                { opacity: 1, transform: 'none' },
              ]
            : [{ opacity: 0 }, { opacity: 1 }],
          { duration: SLIDE_MS, easing: EASING },
        )
      } else if (animateMotion && oldTop !== newTop) {
        // Overtakers ride above the rows they pass
        el.style.position = 'relative'
        el.style.zIndex = moved !== undefined && moved > 0 ? '2' : '1'
        el.animate(
          [
            { transform: `translateY(${oldTop - newTop}px)` },
            { transform: 'none' },
          ],
          { duration: SLIDE_MS, easing: EASING },
        ).onfinish = () => {
          el.style.zIndex = ''
        }
      }

      if (moved !== undefined) {
        el.animate(
          [
            { backgroundColor: moved > 0 ? CLIMB_COLOR : DROP_COLOR },
            { backgroundColor: 'transparent' },
          ],
          { duration: SLIDE_MS * 3, easing: 'ease-out' },
        )
      }
    }
  }, [signature, resetKey])

  // Badges fade out a while after the last change
  useEffect(() => {
    if (moves.size === 0) return
    const timer = setTimeout(() => setMoves(new Map()), MOVE_BADGE_MS)
    return () => clearTimeout(timer)
  }, [moves])

  return { rowRef, moves }
}
