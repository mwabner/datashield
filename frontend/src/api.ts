export type Field = { source: string; include: boolean; action: string; target: string; position: number; width: number; prefix: number }
export type Info = Record<string, { class: string; action: string; hits: number }>
export type Data = { rows: number; fields: Field[]; info: Info; qi: string[] }
export type Report = { blocks: string[]; field_blocks: Record<string, string[]>; warnings: string[]; rows: number; columns: number; min_group: number | null; utility: Record<string, { sum_before: number; sum_after: number; nulls_before: number; nulls_after: number }>; notice: string }
export type Preview = { columns: { source: string; target: string | null; action: string }[]; rows: { before: string | null; after: string | null; changed: boolean }[][]; total: number }

let session: Promise<string> | null = null
const open = () => (session ??= fetch('/api/session', { method: 'POST' }).then(r => r.json()).then(j => j.session))

// Tab geschlossen oder neu geladen: Daten im Server sofort verwerfen.
addEventListener('pagehide', event => {
  if (!event.persisted) session?.then(id => fetch('/api/session', { method: 'DELETE', keepalive: true, headers: { 'X-DataShield-Session': id } }))
})

export async function call(path: string, method = 'GET', body?: unknown): Promise<Response> {
  const headers: Record<string, string> = { 'X-DataShield-Session': await open() }
  const form = body instanceof FormData
  if (body !== undefined && !form) headers['Content-Type'] = 'application/json'
  const response = await fetch(path, { method, headers, body: body === undefined ? undefined : form ? body : JSON.stringify(body) })
  if (!response.ok) {
    const detail = await response.json().then(j => j.detail).catch(() => null)
    throw new Error(typeof detail === 'string' ? detail : 'Anfrage fehlgeschlagen.')
  }
  return response
}
export const json = <T,>(path: string, method?: string, body?: unknown) => call(path, method, body).then(r => r.json() as Promise<T>)

export function save(blob: Blob, name: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
