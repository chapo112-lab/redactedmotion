<script lang="ts">
  import type { Card } from './types'
  let { cards, onclose }: { cards: Card[]; onclose: () => void } = $props()
</script>

<div class="help-back">
  <button class="help-dismiss" aria-label="Close help" onclick={onclose}></button>
  <aside class="help">
    <button class="ghost" onclick={onclose}>Close</button>
    <h2>How this bench works</h2>
    <p class="note">
      One card, one job. Pick a card, set the film, hit the green button. Pictures land in
      ~/Moshes/motion. Send to redactedMosh copies the file into ~/Moshes/media.
    </p>
    <p class="note">
      Flashing locks and hard cuts can strobe. If that bothers you, keep Sync off and skip the lens.
    </p>
    {#each cards as card (card.id)}
      <article>
        <p class="kicker">{card.index}</p>
        <h3>{card.title}</h3>
        <p>{card.tutorial}</p>
      </article>
    {/each}
    <article>
      <h3>Logo backdrop</h3>
      <p>The animated code face behind the redactedMotion name is the suite backdrop, shared with redactedMosh and redactedClip. The whole face shows, ears included, scaled to fit, with the name across its chin. It is a small WebP (about 270 KB), so it costs almost nothing. If your Mac or Linux desktop has Reduce motion turned on, a still frame shows instead.</p>
    </article>
    <article>
      <h3>Install</h3>
      <p>From the project folder: <code>./install.sh</code> then <code>motion</code>. The script sees macOS or Linux, installs uv and Python 3.13, then ffmpeg if it is missing.</p>
      <h3>Start and stop</h3>
      <p>install.sh also puts launchers on the Desktop (or run <code>bash launchers/install-launchers.sh</code>): Start redactedMotion, Start redactedMosh, Start redactedClip, Start redacted Suite, and Stop. Each one stops an old copy on its port, rebuilds if the code changed, starts in the background, and opens the browser. On Linux, right-click for Update and start, or Stop. Logs: <code>~/Moshes/logs/motion.log</code>.</p>
    </article>
  </aside>
</div>
