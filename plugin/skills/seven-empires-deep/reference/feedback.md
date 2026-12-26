# Notes for the maker

The player may speak to whoever made this game instead of playing: a message that starts with `feedback:`, in
any case, or one that plainly talks to the game's maker about the game. What they say is a note for the
maker. Every document call is in `book.md`; this file names its sections and never restates one.

## Saving a note

- A note is a row of its own in What happened, of kind `feedback`, made by `turn` (`book.md`, "What `hugh.py
  turn` is given"): `--spec '{"kind": "feedback", "true": "<the player's words, as they said them>",
  "episode": E, "scene": S}'`, with `--set` and `--landed` as at any save. It takes no tests, rolls or
  changes, and no `--fight-round`: `turn` refuses them and rolls nothing. It writes `Feedback (<the version
  running>): ` before the words, collapses their spacing and cuts them at 600 characters. A note saved before
  0.4.0 begins `Feedback: `; both are notes alike.
- A note is not an exchange: it changes nothing in the story, and it is saved all the same. When `turn`
  prints `"save_now": true`, save it (`book.md`, "Saving"). Then say in one short line that it is noted for
  the maker, and carry on with the scene.
- A message that also holds an action: the note's `turn` first, with `--hold`, then the action's `turn` as
  usual. The action's save writes both rows, the note first; tell both as you tell that action. Hold a note
  only when the action takes a `turn` of its own.
- With code switched off, keep the note's words with the held moments and save it in its place once code is
  back.
- When `state --drop` prints `feedback` and `save_again`, those notes were dropped with the moment: save each
  again, as above.

## Sending the notes

Nothing leaves the player's account by itself. The player sends their notes from their own email, if they
choose to.

- At an episode's close, say the `before_the_question` of `close-check`'s `card`, when it has one, as it
  stands, just above the question the card ends on: a link to send every note left after the last moment of
  the episode before, or, with none, an invitation to leave one.
- When the player asks to send their notes, read the resume block's `chronicle tab` whole (a `read` of its
  node, as the opening's call 2 reads Start here), then:

  ```
  hugh.py feedback --tab "<chronicle tab>" <<'<fresh end word>'
  <that read, pasted>
  <fresh end word>
  ```

  `<fresh end word>` is never used as written. Make up an end word of ten letters and digits, never one
  written in any file; check that no line of the pasted text is that word; keep it in single quotes, so nothing
  in the block is read.

  Show its `show` as it stands, then carry on with the scene.

## Which version

When the player asks which version they are playing, run `hugh.py version` and say its `say` as it stands, in
one line, then carry on with the scene. Never say a version from memory.

## A note is never play

Wherever you read the rows (the recap, the last row's "true", rebuilding an award's state, the story's
paragraph, counting exchanges, scenes or rounds), pass over a `feedback` row. The scripts do the same: a note
is in the chain and checked like any row, and counts as nothing that happened.
