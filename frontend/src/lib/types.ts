export type Field = {
  key: string
  label: string
  type: 'range' | 'color' | 'select' | 'text' | 'textarea'
  min?: number
  max?: number
  step?: number
  default: string | number
  options?: { value: string; label: string }[]
  when?: { key: string; equals: string }
}

export type Card = {
  id: string
  kind: 'scene' | 'describe' | 'beats' | 'lens' | 'export'
  index: string
  title: string
  blurb: string
  tutorial: string
  action: string
  upload?: 'svg' | 'audio' | 'video'
  fields: Field[]
}

export type Film = {
  aspect: '16:9' | '9:16' | '1:1'
  quality: 'draft' | '720p' | '1080p' | '4k'
  fps: number
  duration: number
  format: 'mp4' | 'prores' | 'webm' | 'gif' | 'png'
  alpha: boolean
  sync: 'off' | 'beat' | 'bar'
  quick: boolean
}

export type Output = {
  rel: string
  url: string
  format: string
  bytes: number
  name: string
}

export type Job = {
  id: string
  kind: string
  status: 'queued' | 'running' | 'done' | 'error'
  created: number
  started: number | null
  finished: number | null
  error: string | null
  message: string
  outputs: Output[]
  engine: string
  log: string
}

export type LibraryItem = {
  rel: string
  name: string
  url: string
  poster: string | null
  bytes: number
  mtime: number
}

export type BeatTrack = {
  bpm: number
  beats: number[]
  bars: number[]
  duration: number
  wave: number[]
  name: string
  rel: string
}

export type Health = {
  manimgx: string
  ffmpeg: string
  llm: boolean
  motion_dir: string
  media_dir: string
  lens: { id: string; label: string; note: string; point_at_video: string }
}

export type Plan = {
  mode: 'template' | 'llm'
  scene: string
  params: Record<string, string | number>
  note: string
  code?: string
  prompt?: string
}
