<script lang="ts">
  import type { Job } from './types'
  let {
    job,
    note,
    sent,
    tick,
  }: { job: Job | null; note: string; sent: string; tick: number } = $props()

  const output = $derived(job?.outputs?.[0])
  const elapsed = $derived.by(() => {
    void tick
    if (!job?.started) return 0
    const end = job.finished ?? Date.now() / 1000
    return Math.max(0, end - job.started)
  })
</script>

<div class="frame" class:alpha={output?.format === 'webm' || output?.format === 'mov'}>
  <i class="corner tl"></i><i class="corner tr"></i><i class="corner bl"></i><i class="corner br"></i>
  {#if output && (output.format === 'mp4' || output.format === 'webm' || output.format === 'mov')}
    <video src={output.url} controls playsinline>
      <track kind="captions" src="/captions.vtt" srclang="en" label="English" default />
    </video>
  {:else if output && output.format === 'gif'}
    <img class="film" src={output.url} alt="Rendered gif" />
  {:else if job?.status === 'running' || job?.status === 'queued'}
    <div class="empty">
      <h2>{job.status === 'queued' ? 'In the queue' : 'Rendering'}</h2>
      <p>{elapsed.toFixed(0)}s on the clock. Quick look is the short draft if this one is a full frame.</p>
    </div>
  {:else if job?.status === 'error'}
    <div class="empty">
      <h2>That one failed</h2>
      <p class="warn">{job.error}</p>
    </div>
  {:else}
    <div class="empty">
      <h2>Black frame, line art</h2>
      <p>Pick a card, then Render. The film is written to ~/Moshes/motion and plays here.</p>
    </div>
  {/if}
</div>
{#if note}<p class="note">{note}</p>{/if}
{#if job?.message}<p class="note">{job.message}</p>{/if}
{#if job?.engine}<p class="kicker">Engine · {job.engine}</p>{/if}
{#if output}
  <p class="path">{output.name}</p>
  <div class="meta">
    <a class="btn" href={output.url} download={output.name}>Download</a>
    {#if sent}<span class="note">Copied to {sent}</span>{/if}
  </div>
{/if}
{#if job?.log}
  <pre class="log">{job.log}</pre>
{/if}
<p class="foot">Strobing locks and lens cuts can flash. Skip Sync and the lens card if that is a problem.</p>
