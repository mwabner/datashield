import { useEffect, useRef, type ReactNode } from 'react'

/** Waagerechte Leiste mit weichem Rand nur dort, wo noch Inhalt kommt. */
export function Scroll({ className = '', children }: { className?: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current!
    const update = () => {
      const left = el.scrollLeft > 1
      const right = el.scrollLeft + el.clientWidth < el.scrollWidth - 1
      el.dataset.more = left && right ? 'both' : left ? 'left' : right ? 'right' : ''
    }
    update()
    el.addEventListener('scroll', update)
    const observer = new ResizeObserver(update)
    observer.observe(el)
    return () => { el.removeEventListener('scroll', update); observer.disconnect() }
  })
  return <div ref={ref} className={`scroll ${className}`}>{children}</div>
}
