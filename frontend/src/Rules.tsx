import { GripVertical } from 'lucide-react'
import { useState } from 'react'
import type { Data, Field, Report } from './api'
import { ACTIONS, CLASSES, KI_BLOCKED } from './labels'

type Props = {
  data: Data; fields: Field[]; setFields: (f: Field[]) => void; mode: string
  isQi: (source: string) => boolean; setQi: (source: string, on: boolean) => void
  report: Report | null; active: string; setActive: (source: string) => void
}

const withAction = (f: Field, action: string) => ({ ...f, action, include: action !== 'drop' })

function ActionSelect({ value, mode, onChange, label }: { value: string; mode: string; onChange: (v: string) => void; label: string }) {
  return (
    <select className="field" aria-label={label} value={value} onChange={e => onChange(e.target.value)}>
      {Object.entries(ACTIONS).map(([key, text]) => {
        const blocked = mode === 'ki' && KI_BLOCKED.includes(key)
        return <option key={key} value={key} disabled={blocked}>{blocked ? `${text} (im KI-Profil gesperrt)` : text}</option>
      })}
    </select>
  )
}

export function Rules({ data, fields, setFields, mode, isQi, setQi, report, active, setActive }: Props) {
  const [search, setSearch] = useState('')
  const [klass, setKlass] = useState('')
  const [action, setAction] = useState('')
  const [picked, setPicked] = useState<string[]>([])
  const [dragged, setDragged] = useState('')
  const sorted = [...fields].sort((a, b) => a.position - b.position)
  const shown = sorted.filter(f => f.source.toLowerCase().includes(search.toLowerCase())
    && (!klass || data.info[f.source].class === klass) && (!action || f.action === action))
  const current = fields.find(f => f.source === active) ?? sorted[0]
  const update = (source: string, change: (f: Field) => Field) => setFields(fields.map(f => f.source === source ? change(f) : f))
  const bulk = (change: (f: Field) => Field) => setFields(fields.map(f => picked.includes(f.source) ? change(f) : f))

  function move(source: string, to: number) {
    const order = sorted.map(f => f.source)
    const from = order.indexOf(source)
    if (from < 0 || to < 0 || to >= order.length || from === to) return
    order.splice(to, 0, ...order.splice(from, 1))
    setFields(fields.map(f => ({ ...f, position: order.indexOf(f.source) + 1 })))
  }

  return (
    <>
      <div className="flex flex-wrap gap-3">
        <input className="field flex-[1_1_220px]" type="search" placeholder="Felder suchen" aria-label="Felder suchen" value={search} onChange={e => setSearch(e.target.value)} />
        <select className="field" aria-label="Nach Klasse filtern" value={klass} onChange={e => setKlass(e.target.value)}>
          <option value="">Klasse: alle</option>
          {Object.entries(CLASSES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select className="field" aria-label="Nach Maßnahme filtern" value={action} onChange={e => setAction(e.target.value)}>
          <option value="">Maßnahme: alle</option>
          {Object.entries(ACTIONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      <div className="flex flex-wrap items-start gap-4">
        <div className="card min-w-0 flex-[999_1_520px]">
          <div className="flex flex-wrap items-center gap-2 p-2">
            <button className="btn" onClick={() => setPicked(picked.length === shown.length ? [] : shown.map(f => f.source))}>{picked.length && picked.length === shown.length ? 'Auswahl aufheben' : 'Alle auswählen'}</button>
            <strong>{picked.length} ausgewählt</strong>
            <select className="field" aria-label="Maßnahme für Auswahl" value="" disabled={!picked.length} onChange={e => bulk(f => withAction(f, e.target.value))}>
              <option value="" disabled>Maßnahme setzen</option>
              {Object.entries(ACTIONS).filter(([k]) => !(mode === 'ki' && KI_BLOCKED.includes(k))).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <button className="btn" disabled={!picked.length} onClick={() => bulk(f => ({ ...f, include: true, action: f.action === 'drop' ? 'keep' : f.action }))}>In Ausgabe</button>
            <button className="btn" disabled={!picked.length} onClick={() => bulk(f => ({ ...f, include: false }))}>Aus Ausgabe nehmen</button>
            <button className="btn" onClick={() => setFields(data.fields)}>Vorschläge zurücksetzen</button>
          </div>
          {shown.map(f => (
            <div key={f.source} className={`row ${current.source === f.source ? 'active' : ''}`} onFocus={() => setActive(f.source)} onClick={() => setActive(f.source)}
              onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); move(dragged, sorted.indexOf(f)) }}>
              <button className="mute grid min-h-11 cursor-grab place-items-center" draggable aria-label={`${f.source} verschieben: ziehen oder Alt und Pfeiltaste`}
                onDragStart={e => { setDragged(f.source); e.dataTransfer.setData('text/plain', f.source) }}
                onKeyDown={e => {
                  if (!e.altKey || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return
                  e.preventDefault()
                  move(f.source, sorted.indexOf(f) + (e.key === 'ArrowUp' ? -1 : 1))
                }}><GripVertical size={18} strokeWidth={1.75} /></button>
              <input type="checkbox" className="h-[18px] w-[18px]" aria-label={`${f.source} auswählen`} checked={picked.includes(f.source)}
                onChange={e => setPicked(e.target.checked ? [...picked, f.source] : picked.filter(s => s !== f.source))} />
              <button className="min-h-11 truncate text-left font-semibold">{f.source}{report?.field_blocks[f.source] && <span className="red" title={report.field_blocks[f.source].join(', ')}> !</span>}</button>
              <span className="mute hide-small">{CLASSES[data.info[f.source].class]}</span>
              <ActionSelect label={`Maßnahme für ${f.source}`} mode={mode} value={f.include ? f.action : 'drop'} onChange={v => update(f.source, x => withAction(x, v))} />
              <span className="mute hide-small truncate">{f.include && f.action !== 'drop' ? f.target : 'nicht im Export'}</span>
            </div>
          ))}
          {!shown.length && <p className="mute p-4">Kein Feld passt zu Suche und Filter.</p>}
          <p className="mute px-2 py-2 text-[13px]">Ziehen am Griff ändert die Reihenfolge. Mit Tastatur: Alt und Pfeiltaste.</p>
        </div>
        <aside className="card flex-[1_1_240px]" aria-label="Einstellungen zum Feld">
          <div className="pad">
            <h2>{current.source}</h2>
            <p className="mute">{CLASSES[data.info[current.source].class]}, {data.info[current.source].hits} Treffer</p>
            <label className="stack">Ausgabename
              <input className="field" value={current.target} maxLength={200} onChange={e => update(current.source, f => ({ ...f, target: e.target.value }))} />
            </label>
            {current.action === 'bucket' && <label className="stack">Intervallbreite
              <input className="field" type="number" min={1} max={100000} value={current.width} onChange={e => update(current.source, f => ({ ...f, width: Math.trunc(Number(e.target.value)) }))} />
            </label>}
            {current.action === 'prefix' && <label className="stack">Präfixlänge (1 bis 4)
              <input className="field" type="number" min={1} max={4} value={current.prefix} onChange={e => update(current.source, f => ({ ...f, prefix: Math.trunc(Number(e.target.value)) }))} />
            </label>}
            <label className="check"><input type="checkbox" disabled={!current.include || current.action === 'drop'} checked={isQi(current.source)} onChange={e => setQi(current.source, e.target.checked)} />In Gruppenprüfung einbeziehen</label>
            {report?.field_blocks[current.source]?.map(r => <p key={r} className="red">{r}</p>)}
          </div>
        </aside>
      </div>
    </>
  )
}
