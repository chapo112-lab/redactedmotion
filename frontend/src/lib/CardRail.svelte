<script lang="ts">
  import type { Card } from './types'
  let { cards, selected, onselect }: { cards: Card[]; selected: string; onselect: (id: string) => void } =
    $props()
</script>

<p class="kicker">Cards</p>
{#each cards as card (card.id)}
  <button class="card" class:on={card.id === selected} onclick={() => onselect(card.id)}>
    <span class="idx">{card.index}</span>
    <strong>{card.title}</strong>
    <span>{card.blurb}</span>
  </button>
{/each}
