# Dungeons

Read when the hero goes into a dungeon, or back into one. It builds on `telling.md` and says nothing of it again.

A dungeon comes only as a road's offer, from someone the hero knows who wants something from a ruin the world
names. The player takes it by choosing that road. It is explored room by room over more than one sitting. While
it is open, every set of roads offers going back down and nothing new.

## The calls

Each exchange inside is one `turn`, with `"dungeon"` in its spec, and its save when due. Nothing else is called
to move, to check for wandering groups or to write the Map. Its `"dungeon"` is one of:

- `{}`: look about.
- `{"go": "<where>"}`: a way on as `ways_on` names it, a room the hero has seen, `in`, or `out`. A room seen far
  off is one message: the script takes the ways the hero knows and rolls what lies on them.
- `{"search": true}`: hidden ways, a trap and treasure here. `{"sprung": true}`: a trap went off.
- `{"rest": "short"}` (an hour) or `{"rest": "long"}` (eight hours). The written rule: a short rest makes one
  wandering check, met on a 1 or 2 of a d6; a long rest makes three, each met on 1 to 3. In the room `behind`
  calls the rest place, each meets only on a 1. Going out to rest is always open: `{"go": "out"}`, then the
  rest as anywhere.
- `{"group": "<letter>", "did": "<what>"}`: `helped`, `harmed`, `dealt` (talked round), `won`, `driven-off`,
  `bypassed`, or `turned` with `"against": "<another letter>"`.
- `{"leave": "for good"}`: the hero gives it up.

The save that makes the Map tab, or a later dungeon's table on it, leaves one step: the next dungeon turn adds
`"map": {"table": "<the new table's id>", "node": "<the Map tab's node>"}` from that save's reply (`"node"` only
when the tab was made). Until then `turn` refuses. Every refusal comes before any die.

A dungeon turn is ten minutes: each room entered, each search. Every second one the script makes a wandering
check behind the screen; its die goes in this exchange's row. Nothing counts food, water or light.

## What `turn` prints

- `dungeon.here`: what the hero meets, to tell in your own words: `room`, `level`, `first_time`, `landmark`,
  `clue`, `group` (its `letter`, `name`, `wants`, `standing`, `can_talk`, `how_many`, `settled`), `sign`,
  `trap`, `work_out`, `found`, `found_hidden`, `rest` (`held` or `broken`), `met` (a wandering group), `regrouped`,
  `group_now`.
- `dungeon.behind`: behind the screen: a group's `fight`, `size`, `xp`, `pay`, a `trap`, the `rest_place`, the
  `deep` place, `treasure` hidden or taken, `minutes`, `turns` and `status`.
- `ways_on`: the ways on from here, shown whole as the reply's last line.

## Telling it

- In a dungeon, surroundings are the landmark and the ways on first, then one sense: a sound, a smell, cold or
  light. Back in a room, one thing changed.
- Those who live here want things and say so: `wants` is what they say or show first. With `can_talk`, they talk
  before they fight. Never tell the player a fight is safe.
- Tell a clue plainly when the hero comes on it; three point at the deep place.
- The reply ends on `ways_on` and what else the room offers: talk, search, rest, go out.
- In calls, the dungeon is its code and each room the name the hero has seen. Never name a room not yet seen.

## Groups and pay

- A group fought is played as any fight, with `behind`'s creatures, and paid as one (`book.md`, "Paying
  experience"), with `pay`; then `"did": "won"` or `"driven-off"`.
- A group got past another way: `"did": "bypassed"`, and `award --kind fight --outcome bypassed --group <its
  letter> --foe '<its name>'`, which pays half and holds half, as a planned fight got past.
- What the hero did stays done. A group driven off, or turned on by another, is hurt; it has regrouped when the
  hero comes back after going out.
- The deep place's fight is settled only there, where `--group` pays it; that settled and the hero out, the
  dungeon is finished. Treasure pays no experience.

`hugh.py read-dungeon <code>` rebuilds a dungeon behind the screen, with any check it fails.
