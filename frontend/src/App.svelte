<script lang="ts">
  import { onMount } from 'svelte'
  import * as api from './lib/api'
  import CardRail from './lib/CardRail.svelte'
  import HelpPanel from './lib/HelpPanel.svelte'
  import Inspector from './lib/Inspector.svelte'
  import Stage from './lib/Stage.svelte'
  import type { BeatTrack, Card, Film, Health, Job, LibraryItem } from './lib/types'

  let cards = $state<Card[]>([])
  let health = $state<Health | null>(null)
  let bootError = $state('')
  let selected = $state('sacred')
  let values = $state<Record<string, Record<string, string | number>>>({})
  let film = $state<Film>({
    aspect: '16:9',
    quality: '1080p',
    fps: 24,
    duration: 5,
    format: 'mp4',
    alpha: false,
    sync: 'off',
    quick: false,
  })
  let track = $state<BeatTrack | null>(null)
  let items = $state<LibraryItem[]>([])
  let source = $state('')
  let job = $state<Job | null>(null)
  let busy = $state(false)
  let note = $state('')
  let sent = $state('')
  let help = $state(false)
  let tick = $state(0)

  const card = $derived(cards.find((item) => item.id === selected) ?? cards[0])

  onMount(() => {
    const timer = setInterval(() => {
      tick += 1
    }, 500)
    boot()
    return () => clearInterval(timer)
  })

  async function boot() {
    try {
      health = await api.health()
      cards = await api.gallery()
      for (const item of cards) {
        values[item.id] = {}
        for (const field of item.fields) values[item.id][field.key] = field.default
      }
      items = await api.library()
      if (!source && items[0]) source = items[0].rel
    } catch (error) {
      bootError = error instanceof Error ? error.message : 'The engine is not up.'
    }
  }

  function onchange(key: string, value: string | number) {
    values[selected][key] = value
  }

  function onfilm(patch: Partial<Film>) {
    film = { ...film, ...patch }
  }

  async function follow(id: string) {
    busy = true
    sent = ''
    try {
      while (true) {
        job = await api.job(id)
        if (job.status === 'done' || job.status === 'error') break
        await new Promise((resolve) => setTimeout(resolve, 700))
      }
      items = await api.library()
      if (job.outputs[0]) source = job.outputs[0].rel
    } finally {
      busy = false
    }
  }

  async function renderScene(quick: boolean) {
    if (!card || card.kind !== 'scene') return
    note = ''
    const started = await api.render({
      scene: card.id,
      params: values[card.id],
      film: { ...film, quick },
      beats: track?.beats ?? [],
      audio_rel: film.sync !== 'off' ? track?.rel : null,
    })
    await follow(started.id)
  }

  async function describe() {
    const prompt = String(values.describe?.prompt ?? '').trim()
    if (!prompt) {
      note = 'Write a sentence first.'
      return
    }
    busy = true
    try {
      const plan = await api.describe(prompt, film.duration)
      note = plan.note
      if (plan.mode === 'llm' && plan.code) {
        const started = await api.render({
          scene: 'custom',
          code: plan.code,
          prompt,
          film,
          beats: track?.beats ?? [],
        })
        await follow(started.id)
        return
      }
      selected = plan.scene
      values[plan.scene] = { ...(values[plan.scene] ?? {}), ...plan.params }
      const started = await api.render({
        scene: plan.scene,
        params: values[plan.scene],
        film,
        beats: track?.beats ?? [],
        prompt,
      })
      await follow(started.id)
    } catch (error) {
      note = error instanceof Error ? error.message : 'Could not match that.'
      busy = false
    }
  }

  async function readBeats(file: File) {
    busy = true
    note = ''
    try {
      track = await api.beats(file)
      film = { ...film, sync: 'beat' }
      note = `${track.bpm} BPM from ${track.name}. Sync is set to beats.`
    } catch (error) {
      note = error instanceof Error ? error.message : 'Could not read that audio.'
    } finally {
      busy = false
    }
  }

  async function takeFile(file: File) {
    const saved = await api.upload(file)
    if (card?.upload === 'svg') {
      values[selected].svg_rel = saved.rel
      values[selected].svg_name = saved.name
      note = `SVG ready: ${saved.name}`
    } else {
      items = [{ rel: saved.rel, name: saved.name, url: '/api/library/' + saved.rel, poster: null, bytes: file.size, mtime: Date.now() }, ...items]
      source = saved.rel
      note = `Loaded ${saved.name}`
    }
  }

  async function runLens() {
    if (!source) return
    const started = await api.lens({
      source,
      cut: String(values.lens?.cut ?? 'half'),
      beats: track?.beats ?? [],
      film,
    })
    await follow(started.id)
  }

  async function runExport() {
    if (!source) return
    const started = await api.exportFilm({ source, film })
    await follow(started.id)
  }

  async function send() {
    const rel = job?.outputs?.[0]?.rel || source
    if (!rel) {
      note = 'Render something first.'
      return
    }
    try {
      const result = await api.send(rel)
      sent = result.dest
    } catch (error) {
      note = error instanceof Error ? error.message : 'Could not copy that file.'
    }
  }
</script>

{#if bootError}
  <div class="boot">
    <div>
      <h2>The engine is not answering</h2>
      <p class="note">{bootError}</p>
      <p class="note">Start it with <code>motion</code>, then refresh.</p>
    </div>
  </div>
{:else if !card}
  <div class="boot"><p class="note">Loading cards…</p></div>
{:else}
  <div class="shell">
    <header class="top">
      <div class="brand logo-plate">
        <div class="mark">+</div>
        <div>
          <h1>redactedMotion</h1>
          <small>sister to redactedMosh</small>
        </div>
      </div>
      <div class="pills">
        <span class="pill">manimgx <strong>{health?.manimgx ?? '…'}</strong></span>
        <span class="pill">lens <strong>{health?.lens.id === 'ff-tracking' ? 'ff-tracking' : 'opencv'}</strong></span>
        {#if track}<span class="pill">{track.bpm} BPM</span>{/if}
      </div>
      <button class="ghost" onclick={() => (help = true)}>Help</button>
    </header>
    <aside class="rail">
      <CardRail {cards} {selected} onselect={(id) => (selected = id)} />
    </aside>
    <main class="stage">
      <Stage {job} {note} {sent} {tick} />
    </main>
    <aside class="inspector">
      <Inspector
        {card}
        values={values[card.id]}
        {film}
        {track}
        {items}
        {source}
        {busy}
        lensNote={health?.lens.note ?? ''}
        {onchange}
        {onfilm}
        onsource={(rel) => (source = rel)}
        onfile={takeFile}
        onbeats={readBeats}
        onrender={() => renderScene(false)}
        onquick={() => renderScene(true)}
        ondescribe={describe}
        onlens={runLens}
        onexport={runExport}
        onsend={send}
      />
    </aside>
  </div>
{/if}

{#if help}
  <HelpPanel {cards} onclose={() => (help = false)} />
{/if}
