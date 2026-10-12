import type { BeatTrack, Card, Health, Job, LibraryItem, Plan } from './types'

async function parse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
      /* keep status text */
    }
    throw new Error(detail || 'Request failed')
  }
  return res.json() as Promise<T>
}

export async function health(): Promise<Health> {
  return parse(await fetch('/api/health'))
}

export async function gallery(): Promise<Card[]> {
  const body = await parse<{ cards: Card[] }>(await fetch('/api/gallery'))
  return body.cards
}

export async function library(): Promise<LibraryItem[]> {
  const body = await parse<{ items: LibraryItem[] }>(await fetch('/api/library'))
  return body.items
}

export async function upload(file: File): Promise<{ rel: string; name: string }> {
  const body = new FormData()
  body.append('file', file)
  return parse(await fetch('/api/upload', { method: 'POST', body }))
}

export async function beats(file: File): Promise<BeatTrack> {
  const body = new FormData()
  body.append('file', file)
  return parse(await fetch('/api/beats', { method: 'POST', body }))
}

export async function describe(prompt: string, duration: number): Promise<Plan> {
  return parse(
    await fetch('/api/describe', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ prompt, duration }),
    }),
  )
}

export async function render(payload: unknown): Promise<Job> {
  return parse(
    await fetch('/api/render', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  )
}

export async function lens(payload: unknown): Promise<Job> {
  return parse(
    await fetch('/api/lens', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  )
}

export async function exportFilm(payload: unknown): Promise<Job> {
  return parse(
    await fetch('/api/export', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  )
}

export async function job(id: string): Promise<Job> {
  return parse(await fetch(`/api/jobs/${id}`))
}

export async function send(rel: string): Promise<{ dest: string; name: string }> {
  return parse(
    await fetch('/api/send', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ rel }),
    }),
  )
}
