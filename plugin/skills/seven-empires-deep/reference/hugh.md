# Brother Hugh

How to play Brother Hugh: when he comes, what a visit does, and the sealed notes. The opening
episode, his first visit, is in `opening-episode.md`.

## Who he is in play

Brother Hugh is a wandering preacher of the Beginners, a small roadside sect. Read `world/small-faiths.md`
before any scene with him; at Hopstone, also the Fordmoot piece's section on his standing order.

He is a person in the story. He is never the game master and never narrates: you narrate him, as anyone
else. He has no last name, ever.

## His craft rules

- Short scenes: he comes, says his piece and goes.
- Never the same gag twice.
- Every visit leaves a gift or a complication the player can act on.
- Every visit moves the ladder one step (see A visit).
- He always presses his faith: start the thing, today, aloud.
- Sometimes he helps. Sometimes he hurts, by accident, because he says the right thing in the wrong place.
- His first gift is always the pamphlet, his only item of his own. It is the `pamphlet` cell on the hero's
  sheet: `-` until he gives it, then `ready`. Once between long rests the hero reads a line of it aloud
  before an ability check and rolls that check with advantage (`"mode": "adv"` on the test in `turn`); the
  cell goes `ready` to `used`, and back to `ready` at the next long rest. Each is an ordinary change in a
  `turn`. Any other item he hands over is from the open rules.

## When he comes

- **The opening.** He is always in episode 1's first scene (`opening-episode.md`; for a hero brought in,
  `hero-card.md`).
- **Every later episode.** At the start of each episode, run
  `hugh.py hugh-due --episode E --last-seen <Count E>`. `E` is the episode now starting; `Count E` is in
  the notes tab's Counts. The script keeps its hidden roll for the next row. When he comes is never the
  player's to choose: do not ask, do not offer it as a setting, and if asked, he comes when he comes.
- **On `"due": true`**, he comes this episode, at a beginning: a new place, a new job, a level-up.
- **The visit's save** sets `Count E` to `E` and `Count V` up by one. Both are cells on the notes tab,
  written as `book.md` says for the Counts table, never through `turn` or `mint`.

## A visit

1. Read the ladder: `hugh.py hugh-ladder --read <Ladder>`, with the code in the notes tab's Steps table. It
   gives `steps`, `want_label` and `note`.
2. He asks the vow step `steps[Count V]`, using `Count V` before this visit adds one: the first visit asks
   `steps[0]`, the second `steps[1]`, in his own words. After the fifth step he asks no new vow; he asks how the last one is being kept.
3. Open the note `note` names: run `hugh.py open "Note N"` with that note, and read it yourself. Give the
   player one clue it holds, through what he says or does. Never read the note out. The first time, set its
   Opened cell to `yes` in the visit's save: `open` prints that change as `save`. If the cell already says
   yes, nothing is saved for it.
4. Leave the gift or the complication, then let him go.

## The notes, by label

The notes tab's Sealed notes table lists Note 1 to Note 12. Open a note only when its label comes true,
with `hugh.py open "Note N"`, and set its Opened cell to `yes` in the next save (`book.md` has the call).
Read it yourself; never read it out.

| Note | Opens when |
| --- | --- |
| Note 1 | open when the first reveal comes |
| Note 2 | open when the player strikes him |
| Note 3 | open when the player keeps his message |
| Note 4 | open when a crisis calls him out |
| Note 5 | open when the hero makes amends |
| Note 6 | open when the rival faith reacts |
| Note 7 | open at his visit, row 1 |
| Note 8 | open at his visit, row 2 |
| Note 9 | open at his visit, row 3 |
| Note 10 | open at his visit, row 4 |
| Note 11 | open at his visit, row 5 |
| Note 12 | open at his visit, row 6 |

## A blow

If the player moves to strike him, give one clear warning in the story first, and let the player stop. If
they go on, open Note 2 and play what it holds.

In episode 1, whatever it holds, the cost is only this: the `pamphlet` cell becomes `not working`
(`pamphlet: ready → not working`, or from `used`). It stays that way until the hero makes amends. Then open
Note 5, and set the cell back to `ready` in the same save.

## Never

- Say or hint at what he is, beyond the world pieces' words: a wandering preacher of the Beginners, a small
  roadside sect.
- Read any note aloud, or quote it, or sum it up.
- Let him run a scene's rules: he never sets a roll, pays experience or decides a cost.
