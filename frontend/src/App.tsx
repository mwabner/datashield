import { Check, Download, Eye, EyeOff, Moon, Sun } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { call, json, save, type Data, type Field, type Preview, type Report } from './api'
import { ACTIONS, CLASSES, DELIMITERS, FORMATS, STEPS } from './labels'
import { Rules } from './Rules'
import { Scroll } from './Scroll'

type Settings = { mode: string; domain: string; k: number; output: string; delimiter: string; filename: string }
const DEFAULTS: Settings = { mode: 'analytics', domain: 'demo', k: 5, output: 'csv', delimiter: ';', filename: 'datashield_export' }
type Result = { key: string; revision?: number; report?: Report; error?: string }

const short = (v: string | null) => v === null ? 'leer' : v.startsWith('DS_') ? v.slice(0, 11) + '…' : v

export function App() {
  const [step, setStep] = useState(0)
  const [data, setData] = useState<Data | null>(null)
  const [source, setSource] = useState('')
  const [loadCount, setLoadCount] = useState(0)
  const [fields, setFields] = useState<Field[]>([])
  const [settings, setSettings] = useState(DEFAULTS)
  const [qiChoice, setQiChoice] = useState<Record<string, boolean>>({})
  const [result, setResult] = useState<Result>({ key: '' })
  const [seen, setSeen] = useState('')
  const [reveal, setReveal] = useState(false)
  const [preview, setPreview] = useState<(Preview & { key: string }) | null>(null)
  const [purpose, setPurpose] = useState('')
  const [confirmed, setConfirmed] = useState('')
  const [active, setActive] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [theme, setTheme] = useState(() => {
    try { const stored = localStorage.getItem('datashield-theme'); if (stored) return stored } catch { /* Speicher gesperrt */ }
    return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  })
  const queue = useRef<Promise<unknown>>(Promise.resolve())

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('datashield-theme', theme) } catch { /* nur Komfort */ }
  }, [theme])

  const included = (f: Field) => f.include && f.action !== 'drop'
  const isQi = (name: string) => {
    const f = fields.find(x => x.source === name)
    return !!f && !!data && included(f) && (qiChoice[name] ?? data.info[name].class === 'quasi')
  }
  const config = data && { fields, mode: settings.mode, domain: settings.domain, k: settings.k, qi: fields.map(f => f.source).filter(isQi), output: settings.output, delimiter: settings.delimiter, filename: settings.filename }
  const key = config ? JSON.stringify([loadCount, config]) : ''
  const synced = !!key && result.key === key
  const report = synced ? result.report ?? null : null
  const stale = !!seen && seen !== key
  // Bestätigung und Vorschau gelten nur für genau diesen Stand.
  const isConfirmed = !!key && confirmed === JSON.stringify([key, purpose])

  useEffect(() => { setConfirmed(''); setReveal(false) }, [key])
  useEffect(() => {
    if (!key) return
    const timer = setTimeout(() => {
      // Nacheinander senden, damit der Server nie bei einem älteren Stand endet.
      queue.current = queue.current.then(() => json<{ revision: number; report: Report }>('/api/config', 'PUT', config)
        .then(r => setResult({ key, ...r }))
        .catch((e: Error) => setResult({ key, error: e.message })))
    }, 250)
    return () => clearTimeout(timer)
  }, [key])
  useEffect(() => { if (step >= 4 && report) setSeen(key) }, [step, report, key])
  useEffect(() => {
    setPreview(null)
    if (step !== 3 || !report) return
    let current = true
    json<Preview>('/api/preview', 'POST', { reveal }).then(p => { if (current) setPreview({ ...p, key }) }).catch(e => setError(e.message))
    return () => { current = false }
  }, [step, report, reveal])

  async function run(task: () => Promise<void>) {
    setBusy(true); setError('')
    try { await task() } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }

  function adopt(next: Data) {
    setData(next); setFields(next.fields); setQiChoice({}); setActive(next.fields[0]?.source ?? '')
    setResult({ key: '' }); setLoadCount(n => n + 1); setSeen('')
  }

  const load = (form: FormData, name: string) => run(async () => {
    setData(null); setFields([]); setResult({ key: '' })
    await queue.current
    form.set('mode', settings.mode)
    adopt(await json<Data>('/api/data', 'POST', form))
    setSource(name); setStep(1)
  })

  const changeMode = (mode: string) => run(async () => {
    await queue.current
    const next = await json<Data>('/api/profile', 'POST', { mode })
    setSettings(s => ({ ...s, mode })); adopt(next)
  })

  const loadTemplate = (file: File) => run(async () => {
    const invalid = new Error('Vorlage ungültig oder nicht zum Schema passend.')
    let t
    try { t = JSON.parse(await file.text()) } catch { throw invalid }
    const sources = data!.fields.map(f => f.source)
    const matches = (names: unknown[]) => names.length === sources.length && sources.every(s => names.includes(s))
    const valid = (f: Field) => f && f.action in ACTIONS && typeof f.include === 'boolean' && typeof f.target === 'string'
      && [f.position, f.width, f.prefix].every(Number.isInteger)
    if (t?.version === 1 && t.rules && matches(Object.keys(t.rules)) && sources.every(s => t.rules[s] in ACTIONS)) {
      setFields(data!.fields.map(f => ({ ...f, action: t.rules[f.source], include: t.rules[f.source] !== 'drop' })))
    } else if (t?.version === 2 && Array.isArray(t.fields) && t.fields.every(valid) && matches(t.fields.map((f: Field) => f.source))) {
      // Anderes Profil: erst neu einordnen, sonst setzt "Vorschläge zurücksetzen" die alten Regeln.
      if ((t.mode === 'analytics' || t.mode === 'ki') && t.mode !== settings.mode) {
        await queue.current
        adopt(await json<Data>('/api/profile', 'POST', { mode: t.mode }))
      }
      setFields(t.fields)
      setSettings(s => Object.fromEntries(Object.entries(s).map(([k, v]) => [k, typeof t[k] === typeof v ? t[k] : v])) as Settings)
      if (Array.isArray(t.qi)) setQiChoice(Object.fromEntries(sources.map(s => [s, t.qi.includes(s)])))
    } else throw invalid
  })

  const saveTemplate = () => save(new Blob([JSON.stringify({ version: 2, ...config }, null, 2)], { type: 'application/json' }), 'policy.json')
  const saveReport = () => run(async () => save(await (await call('/api/report')).blob(), 'pruefbericht.json'))
  const download = () => run(async () => {
    await call('/api/approve', 'POST', { revision: result.revision, purpose, confirmed: true })
    const file = await (await call('/api/export', 'POST', { revision: result.revision, purpose })).blob()
    const name = settings.filename.replace(/[^A-Za-z0-9_-]/g, '').slice(0, 80) || 'datashield_export'
    save(file, `${name}.${settings.output}`)
  })
  const changePurpose = (value: string) => {
    setPurpose(value); setConfirmed('')
    call('/api/approve', 'DELETE').catch(() => {})
  }
  const clear = () => { if (confirm('Sitzung leeren? Datei und Regeln werden verworfen.')) call('/api/session', 'DELETE').finally(() => location.reload()) }

  const titles = [['Daten laden', 'Die Datei verlässt diesen Rechner nicht.'], ['Was in der Datei steckt', data ? `${data.fields.length} Felder, automatisch eingeordnet.` : ''], ['Feldregeln', 'Lege je Feld fest, was damit passiert.'], ['Vorher und nachher', 'So ändern sich die Werte.'], ['Prüfung', 'Technische Prüfungen. Keine Freigabe durch das Programm.'], ['Export', 'Freigeben und herunterladen.']]
  const next = ['Analysieren', 'Regeln festlegen', 'Vorschau ansehen', 'Prüfen', 'Zur Freigabe']
  const blocked = !!report?.blocks.length

  return (
    <div className="app">
      <nav className="nav" aria-label="Arbeitsschritte">
        <div className="px-3">
          <div className="text-[21px] font-bold">DataShield</div>
          <div className="truncate text-[13px]" style={{ color: 'var(--navmute)' }}>{data ? `${source}, ${data.rows} Zeilen` : 'Keine Datei'}</div>
        </div>
        <Scroll><div className="steps">
          {STEPS.map((label, i) => {
            const outdated = i >= 4 && stale
            return (
              <button key={label} className="step" aria-current={i === step ? 'step' : undefined} disabled={i > 0 && !data} onClick={() => setStep(i)}>
                <span className="grid h-6 w-6 flex-none place-items-center rounded-full border border-current text-xs">
                  {data && i < step && !outdated ? <Check size={14} strokeWidth={2.25} aria-label="erledigt" /> : i + 1}
                </span>
                <span>{label}{outdated && <small>veraltet, neu prüfen</small>}</span>
              </button>
            )
          })}
        </div></Scroll>
        <div className="mt-auto flex flex-wrap gap-1 px-3 max-[700px]:mt-0">
          <p className="text-[13px] max-[700px]:hidden" style={{ color: 'var(--navmute)' }}>Verarbeitung nur auf diesem Rechner. Verwendung ausdrücklich auf eigene Gefahr.</p>
          <button className="step" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            <span className="swap"><Moon size={18} strokeWidth={1.75} className={theme === 'dark' ? 'off' : ''} /><Sun size={18} strokeWidth={1.75} className={theme === 'dark' ? '' : 'off'} /></span>
            {theme === 'dark' ? 'Helle Darstellung' : 'Dunkle Darstellung'}
          </button>
          <button className="step" onClick={clear}>Sitzung leeren</button>
        </div>
      </nav>

      <main className="work">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div><h1>{titles[step][0]}</h1><p className="mute">{titles[step][1]}</p></div>
          {step < 5 && <button className="btn main" disabled={!data || busy} onClick={() => setStep(step === 4 && blocked ? 2 : step + 1)}>{step === 4 && blocked ? 'Regeln ändern' : next[step]}</button>}
        </header>

        {data && (
          <section className="band" aria-label="Was in den Export kommt">
            {[...fields].sort((a, b) => a.position - b.position).map(f => {
              const state = !included(f) ? ['out', 'entfällt'] : f.action === 'keep' ? ['keep', 'bleibt'] : ['chg', ACTIONS[f.action]]
              return <div key={f.source} className={state[0]}><strong>{f.source}</strong><div className="text-xs">{state[1]}</div></div>
            })}
          </section>
        )}
        <div role="status">
          {error && <p className="card red p-4">{error}</p>}
          {synced && result.error && <p className="card red p-4">{result.error}</p>}
          {busy && <p className="mute">Wird verarbeitet …</p>}
        </div>

        {step === 0 && <Import busy={busy} load={load} />}

        {step === 1 && data && (
          <>
            <div className="grid gap-4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(240px,1fr))' }}>
              {Object.entries(CLASSES).map(([klass, label]) => {
                const names = fields.filter(f => data.info[f.source].class === klass)
                if (!names.length) return null
                return <div key={klass} className="card"><div className="pad">
                  <h2 className={klass === 'sensitive' ? 'red' : ''}>{label}: {names.length}</h2>
                  <ul>{names.map(f => <li key={f.source}><strong>{f.source}</strong>: {ACTIONS[f.action]}{data.info[f.source].hits > 0 && `, Muster in ${data.info[f.source].hits} Werten`}</li>)}</ul>
                </div></div>
              })}
            </div>
            <div className="card"><div className="pad">
              <h2>Profil und Einstellungen</h2>
              <div className="flex flex-wrap gap-3">
                {[['analytics', 'Datenanalyse'], ['ki', 'KI-Datenschutz (strenger)']].map(([mode, label]) =>
                  <button key={mode} className={`btn ${settings.mode === mode ? 'main' : ''}`} aria-pressed={settings.mode === mode} disabled={busy} onClick={() => settings.mode !== mode && changeMode(mode)}>{label}</button>)}
              </div>
              <div className="flex flex-wrap gap-3">
                <label className="stack">Mindestgruppengröße k<input className="field" type="number" min={2} max={100} value={settings.k} onChange={e => setSettings({ ...settings, k: Math.trunc(Number(e.target.value)) })} /></label>
                <label className="stack">Projektdomäne<input className="field" maxLength={100} value={settings.domain} onChange={e => setSettings({ ...settings, domain: e.target.value })} /></label>
                <label className="stack">Intervallbreite für alle Felder<input className="field" type="number" min={1} max={100000} defaultValue={fields[0]?.width ?? 10} onChange={e => { const width = Math.trunc(Number(e.target.value)); if (width > 0) setFields(fields.map(f => ({ ...f, width }))) }} /></label>
                <label className="stack">Vorlage laden (JSON)<input className="field py-2" type="file" accept=".json,application/json" onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) loadTemplate(f) }} /></label>
              </div>
              <p className="mute">Die Erkennung arbeitet mit Spaltennamen und Mustern. Sie ist unvollständig.</p>
            </div></div>
          </>
        )}

        {step === 2 && data && <Rules data={data} fields={fields} setFields={setFields} mode={settings.mode} isQi={isQi}
          setQi={(name, on) => setQiChoice({ ...qiChoice, [name]: on })} report={report} active={active} setActive={setActive} />}

        {step === 3 && data && (
          <>
            <div className="flex flex-wrap items-center gap-3">
              <button className="btn" aria-pressed={reveal} onClick={() => setReveal(!reveal)}>
                <span className="swap"><Eye size={18} strokeWidth={1.75} className={reveal ? 'off' : ''} /><EyeOff size={18} strokeWidth={1.75} className={reveal ? '' : 'off'} /></span>
                {reveal ? 'Werte verdecken' : 'Werte bewusst einblenden'}
              </button>
              <span className="mute">{preview ? `Erste ${preview.rows.length} von ${preview.total} Zeilen.` : 'Vorschau wird erstellt …'}</span>
            </div>
            {preview && preview.key === key && (
              <Scroll className="card"><table>
                <thead><tr>{preview.columns.map(c => <th key={c.source}>{c.source}{c.target && c.target !== c.source && <span className="mute"> → {c.target}</span>}</th>)}</tr></thead>
                <tbody>{preview.rows.map((row, i) => <tr key={i}>{row.map((cell, j) => {
                  if (preview.columns[j].target === null) return <td key={j}><span className="gone">{cell.before ?? 'leer'}</span></td>
                  if (!cell.changed) return <td key={j}>{cell.after ?? 'leer'}</td>
                  return <td key={j}><span className="mute">{cell.before ?? 'leer'}</span> <span className="chg-text" title={cell.after ?? undefined}>{short(cell.after)}</span></td>
                })}</tr>)}</tbody>
              </table></Scroll>
            )}
            <p className="mute">Alter Wert grau, neuer Wert türkis und fett. Durchgestrichen und rot: wird entfernt.</p>
          </>
        )}

        {step === 4 && data && (report ? (
          <>
            <div className="card" style={blocked ? { borderColor: 'var(--red)' } : undefined}><div className="pad">
              {blocked ? <>
                <h2 className="red">Export gesperrt</h2>
                <ul className="flex flex-col gap-2">{report.blocks.map(reason => (
                  <li key={reason} className="flex flex-wrap items-center gap-2">{reason}
                    {Object.entries(report.field_blocks).filter(([, r]) => r.includes(reason)).map(([name]) =>
                      <button key={name} className="btn" onClick={() => { setActive(name); setStep(2) }}>Feld {name} öffnen</button>)}
                  </li>))}</ul>
              </> : <h2 className="chg-text">Konfigurierte technische Prüfungen bestanden</h2>}
              {report.warnings.map(w => <p key={w} className="warn">{w}</p>)}
              <p>{report.rows} Datensätze, {report.columns} Ausgabefelder, {fields.length - report.columns} entfernt</p>
            </div></div>
            <div className="grid gap-4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))' }}>
              <div className="card"><div className="pad">
                <h2>Gruppengröße</h2>
                {report.min_group === null ? <p className="mute">Nicht geprüft</p> : [['Kleinste Gruppe', report.min_group, report.min_group < settings.k ? 'var(--red)' : 'var(--teal)'], ['Verlangt (k)', settings.k, 'var(--mute)']].map(([label, value, color]) =>
                  <div key={label}><p className="mute">{label}: {value}</p><div className="h-3.5 rounded-full" style={{ background: 'var(--soft)' }}><div className="h-full rounded-full" style={{ background: String(color), width: `${100 * Number(value) / Math.max(report.min_group!, settings.k)}%` }} /></div></div>)}
              </div></div>
              {Object.entries(report.utility).map(([name, u]) => <div key={name} className="card"><div className="pad">
                <h2>Kennzahl {name}</h2>
                <table><tbody>
                  <tr><td>Summe vorher</td><td>{u.sum_before.toLocaleString('de-DE')}</td></tr>
                  <tr><td>Summe nachher</td><td>{u.sum_after.toLocaleString('de-DE')}</td></tr>
                  <tr><td>Fehlwerte vorher / nachher</td><td>{u.nulls_before} / {u.nulls_after}</td></tr>
                </tbody></table>
              </div></div>)}
            </div>
            <div className="flex flex-wrap items-center gap-3"><button className="btn" onClick={saveReport}><Download size={18} strokeWidth={1.75} />Prüfbericht herunterladen</button><span className="mute">{report.notice}</span></div>
          </>
        ) : !result.error && <p className="mute">Wird geprüft …</p>)}

        {step === 5 && data && (
          <div className="grid items-start gap-4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))' }}>
            <div className="card"><div className="pad">
              <h2>Freigabe</h2>
              <label className="stack">Verwendungszweck (wird nicht gespeichert)<input className="field" maxLength={500} value={purpose} onChange={e => changePurpose(e.target.value)} /></label>
              <label className="check"><input type="checkbox" checked={isConfirmed} disabled={!report || blocked || !purpose.trim()} onChange={e => setConfirmed(e.target.checked ? JSON.stringify([key, purpose]) : '')} />Ich habe Spalten, indirekte Identifikatoren, Empfänger und Restrisiken geprüft.</label>
              <button className="btn main" disabled={!isConfirmed || busy} onClick={download}><Download size={18} strokeWidth={2.25} />Geschützte Daten herunterladen</button>
              {blocked && <p className="red">Export gesperrt: {report!.blocks.join(', ')}</p>}
              <p className="mute">Gilt nur für genau diesen Stand. Jede Änderung hebt die Freigabe auf.</p>
            </div></div>
            <div className="card"><div className="pad">
              <h2>Datei</h2>
              <label className="stack">Dateiname<input className="field" maxLength={200} value={settings.filename} onChange={e => setSettings({ ...settings, filename: e.target.value })} /></label>
              <label className="stack">Ausgabeformat<select className="field" value={settings.output} onChange={e => setSettings({ ...settings, output: e.target.value })}>{FORMATS.map(f => <option key={f}>{f}</option>)}</select></label>
              {settings.output === 'csv' && <label className="stack">Trennzeichen<select className="field" value={settings.delimiter} onChange={e => setSettings({ ...settings, delimiter: e.target.value })}>{DELIMITERS.map(([v, l]) => <option key={l} value={v}>{l}</option>)}</select></label>}
              <button className="btn" disabled={!report} onClick={saveReport}>Prüfbericht herunterladen</button>
              <button className="btn" onClick={saveTemplate}>Vorlage speichern</button>
              <p className="mute">Die Vorlage enthält keine Werte, aber Spaltennamen.</p>
            </div></div>
          </div>
        )}
      </main>
    </div>
  )
}

function Import({ busy, load }: { busy: boolean; load: (form: FormData, name: string) => void }) {
  const [format, setFormat] = useState('auto')
  const [encoding, setEncoding] = useState('utf-8-sig')
  const [delimiter, setDelimiter] = useState(';')
  const [sheet, setSheet] = useState(0)

  function send(file: File) {
    const form = new FormData()
    const detected = file.name.split('.').pop()!.toLowerCase()
    form.set('file', file); form.set('format', format === 'auto' ? detected : format)
    form.set('encoding', encoding); form.set('delimiter', delimiter); form.set('sheet', String(sheet))
    load(form, file.name)
  }
  const demo = () => { const form = new FormData(); form.set('demo', 'true'); load(form, 'Beispieldaten') }

  return (
    <>
      <div className="card" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f && !busy) send(f) }}>
        <div className="flex flex-col items-center gap-3 rounded-[var(--inner)] border-2 border-dashed border-[var(--line)] px-6 py-14 text-center">
          <h2>Datei hierher ziehen</h2>
          <p className="mute">CSV, TSV, XLSX, JSON, JSONL oder Parquet. Höchstens 20 MiB und 500.000 Zellen.</p>
          <div className="flex flex-wrap justify-center gap-3">
            <label className="btn focus-within:outline-3">Datei wählen<input type="file" className="sr-only" disabled={busy} accept={FORMATS.map(f => '.' + f).join(',')} onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) send(f) }} /></label>
            <button className="btn" disabled={busy} onClick={demo}>Beispieldaten laden</button>
          </div>
        </div>
      </div>
      <div className="flex flex-wrap gap-3">
        <label className="stack">Format<select className="field" value={format} onChange={e => setFormat(e.target.value)}><option value="auto">nach Dateiendung</option>{FORMATS.map(f => <option key={f}>{f}</option>)}</select></label>
        <label className="stack">Zeichensatz<select className="field" value={encoding} onChange={e => setEncoding(e.target.value)}>{['utf-8-sig', 'cp1252', 'latin1'].map(f => <option key={f}>{f}</option>)}</select></label>
        <label className="stack">CSV-Trennzeichen<select className="field" value={delimiter} onChange={e => setDelimiter(e.target.value)}>{DELIMITERS.map(([v, l]) => <option key={l} value={v}>{l}</option>)}</select></label>
        <label className="stack">Excel-Blatt (0 = erstes)<input className="field" type="number" min={0} value={sheet} onChange={e => setSheet(Math.max(0, Math.trunc(Number(e.target.value))))} /></label>
      </div>
    </>
  )
}
