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
      <h3>Install</h3>
      <p>From the project folder: <code>./install.sh</code> then <code>motion</code>. The script sees macOS or Linux, installs uv and Python 3.13, then ffmpeg if it is missing.</p>
    </article>
  </aside>
</div>
