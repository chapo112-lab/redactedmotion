<script lang="ts">
  import type { BeatTrack, Card, Film, LibraryItem } from './types'

  let {
    card,
    values,
    film,
    track,
    items,
    source,
    busy,
    lensNote,
    onchange,
    onfilm,
    onsource,
    onfile,
    onbeats,
    onrender,
    onquick,
    ondescribe,
    onlens,
    onexport,
    onsend,
  }: {
    card: Card
    values: Record<string, string | number>
    film: Film
    track: BeatTrack | null
    items: LibraryItem[]
    source: string
    busy: boolean
    lensNote: string
    onchange: (key: string, value: string | number) => void
    onfilm: (patch: Partial<Film>) => void
    onsource: (rel: string) => void
    onfile: (file: File) => void
    onbeats: (file: File) => void
    onrender: () => void
    onquick: () => void
    ondescribe: () => void
    onlens: () => void
    onexport: () => void
    onsend: () => void
  } = $props()

  let drag = $state(false)
  const fields = $derived(
    card.fields.filter((field) => !field.when || values[field.when.key] === field.when.equals),
  )

  function take(event: DragEvent, kind: 'audio' | 'video' | 'svg') {
    event.preventDefault()
    drag = false
    const file = event.dataTransfer?.files?.[0]
    if (!file) return
    if (kind === 'audio') onbeats(file)
    else onfile(file)
  }
</script>

<div class="block">
  <p class="kicker">{card.index} · {card.kind}</p>
  <h3>{card.title}</h3>
  <p class="note">{card.tutorial}</p>
</div>

{#if card.id === 'lens'}
  <p class="note">{lensNote}</p>
{/if}

<div class="fields">
  {#each fields as field (field.key)}
    <div class="field">
      <label>
        {field.label}
        {#if field.type === 'range'}<span>{values[field.key]}</span>{/if}
      </label>
      {#if field.type === 'range'}
        <input
          type="range"
          min={field.min}
          max={field.max}
          step={field.step}
          value={values[field.key]}
          oninput={(event) => onchange(field.key, Number((event.target as HTMLInputElement).value))}
        />
      {:else if field.type === 'color'}
        <input
          type="color"
          value={String(values[field.key])}
          oninput={(event) => onchange(field.key, (event.target as HTMLInputElement).value)}
        />
      {:else if field.type === 'select'}
        <select
          value={String(values[field.key])}
          onchange={(event) => onchange(field.key, (event.target as HTMLSelectElement).value)}
        >
          {#each field.options ?? [] as option (option.value)}
            <option value={option.value}>{option.label}</option>
          {/each}
        </select>
      {:else if field.type === 'textarea'}
        <textarea
          value={String(values[field.key] ?? '')}
          oninput={(event) => onchange(field.key, (event.target as HTMLTextAreaElement).value)}
        ></textarea>
      {:else}
        <input
          type="text"
          value={String(values[field.key] ?? '')}
          oninput={(event) => onchange(field.key, (event.target as HTMLInputElement).value)}
        />
      {/if}
    </div>
  {/each}
</div>

{#if card.upload === 'svg'}
  <label
    class="drop"
    class:on={drag}
    ondragover={(event) => { event.preventDefault(); drag = true }}
    ondragleave={() => (drag = false)}
    ondrop={(event) => take(event, 'svg')}
  >
    Drop an SVG outline
    <input type="file" accept=".svg,image/svg+xml" onchange={(event) => {
      const file = (event.target as HTMLInputElement).files?.[0]
      if (file) onfile(file)
    }} />
  </label>
  {#if values.svg_name}<p class="note">Using {values.svg_name}. Clear it by typing a word and rendering without a new file.</p>{/if}
{/if}

{#if card.upload === 'audio'}
  <label
    class="drop"
    class:on={drag}
    ondragover={(event) => { event.preventDefault(); drag = true }}
    ondragleave={() => (drag = false)}
    ondrop={(event) => take(event, 'audio')}
  >
    Drop a WAV or MP3
    <input type="file" accept="audio/*,.wav,.mp3,.flac,.ogg" onchange={(event) => {
      const file = (event.target as HTMLInputElement).files?.[0]
      if (file) onbeats(file)
    }} />
  </label>
{/if}

{#if track}
  <div>
    <p class="kicker">{track.bpm} BPM · {track.beats.length} beats · {track.bars.length} bars</p>
    <div class="wave" aria-hidden="true">
      {#each track.wave as bar, index (index)}
        <i style="height: {Math.max(8, bar * 100)}%"></i>
      {/each}
    </div>
    <p class="note">{track.name} · {track.duration.toFixed(1)}s</p>
  </div>
{/if}

{#if card.kind === 'lens' || card.kind === 'export'}
  <div class="field">
    <label>Film</label>
    <select value={source} onchange={(event) => onsource((event.target as HTMLSelectElement).value)}>
      <option value="">Pick a render</option>
      {#each items as item (item.rel)}
        <option value={item.rel}>{item.name}</option>
      {/each}
    </select>
  </div>
{/if}

{#if card.upload === 'video'}
  <label
    class="drop"
    class:on={drag}
    ondragover={(event) => { event.preventDefault(); drag = true }}
    ondragleave={() => (drag = false)}
    ondrop={(event) => take(event, 'video')}
  >
    Or drop a video
    <input type="file" accept="video/*" onchange={(event) => {
      const file = (event.target as HTMLInputElement).files?.[0]
      if (file) onfile(file)
    }} />
  </label>
{/if}

<div class="film">
  <p class="kicker">Film</p>
  <div class="grid2">
    <div class="field">
      <label>Frame</label>
      <select value={film.aspect} onchange={(event) => onfilm({ aspect: (event.target as HTMLSelectElement).value as Film['aspect'] })}>
        <option value="16:9">16:9</option>
        <option value="9:16">9:16</option>
        <option value="1:1">1:1</option>
      </select>
    </div>
    <div class="field">
      <label>Size</label>
      <select value={film.quality} onchange={(event) => onfilm({ quality: (event.target as HTMLSelectElement).value as Film['quality'] })}>
        <option value="draft">Draft</option>
        <option value="720p">720p</option>
        <option value="1080p">1080p</option>
        <option value="4k">4K</option>
      </select>
    </div>
    <div class="field">
      <label>FPS</label>
      <select value={String(film.fps)} onchange={(event) => onfilm({ fps: Number((event.target as HTMLSelectElement).value) })}>
        <option value="12">12</option>
        <option value="24">24</option>
        <option value="30">30</option>
        <option value="60">60</option>
      </select>
    </div>
    <div class="field">
      <label>Seconds · {film.duration}</label>
      <input type="range" min="2" max="12" step="0.5" value={film.duration} oninput={(event) => onfilm({ duration: Number((event.target as HTMLInputElement).value) })} />
    </div>
  </div>
  <div class="field">
    <label>File</label>
    <select value={film.format} onchange={(event) => onfilm({ format: (event.target as HTMLSelectElement).value as Film['format'] })}>
      <option value="mp4">MP4 · H.264</option>
      <option value="prores">ProRes 4444</option>
      <option value="webm">WebM</option>
      <option value="gif">GIF</option>
      <option value="png">PNG sequence</option>
    </select>
  </div>
  <label class="check">
    <input type="checkbox" checked={film.alpha} onchange={(event) => onfilm({ alpha: (event.target as HTMLInputElement).checked })} />
    Knock out black (WebM, ProRes, PNG)
  </label>
  <div class="field">
    <label>Sync</label>
    <select
      value={film.sync}
      disabled={!track}
      onchange={(event) => onfilm({ sync: (event.target as HTMLSelectElement).value as Film['sync'] })}
    >
      <option value="off">Off</option>
      <option value="beat">Beats</option>
      <option value="bar">Bars</option>
    </select>
  </div>
</div>

<div class="actions">
  {#if card.kind === 'scene'}
    <button class="btn primary" disabled={busy} onclick={onrender}>{busy ? 'Working' : card.action}</button>
    <button class="btn" disabled={busy} onclick={onquick}>Quick look · 12 fps draft</button>
  {:else if card.kind === 'describe'}
    <button class="btn primary" disabled={busy} onclick={ondescribe}>{busy ? 'Working' : card.action}</button>
  {:else if card.kind === 'lens'}
    <button class="btn primary" disabled={busy || !source} onclick={onlens}>{busy ? 'Working' : card.action}</button>
  {:else if card.kind === 'export'}
    <button class="btn primary" disabled={busy || !source} onclick={onexport}>{busy ? 'Working' : card.action}</button>
  {:else}
    <p class="note">Read a track above. Then render any picture with Sync set to Beats.</p>
  {/if}
  <button class="btn" disabled={busy} onclick={onsend}>Send to redactedMosh</button>
</div>
