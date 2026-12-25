> ⚠️ **Warning: this game is addictive.** "One more scene" is a lie you will tell yourself.
> Plan your evening accordingly.

# Seven Empires Deep

```
           .  -  ~  *  ~  -  .
       *                         *
     .       \      |      /       .
    *          \    |    /          *
    ~   - - - -   ( O )   - - - -   ~
    *          /    |    \          *
     .       /      |      \       .
       *                         *
           '  -  ~  *  ~  -  '

    eight cities on the rim   *
    one dead capital at the hub   O
```

A solo fantasy role-playing game. Claude is the game master. You bring a hero and an evening.

You talk. The game master tells the story, rolls real dice and remembers everything. Your campaign
lives in a document in your own Claude account, so you can stop tonight and pick it up next week on
your phone.

## The world

The country is called the Wheel. Eight free cities sit around its rim, rich, rival and arguing.
Straight roads run in from every city to a dead capital at the hub. You can walk there any day.
Walking back is what costs.

Seven empires have held this ground in twelve thousand years. The last one fell three centuries ago.
Its roads, laws and debts did not. The gods are real and meddlesome, but they act only where invited.
So they recruit.

You start at a river ford with a sword, a few coins and a lot of advice. Somewhere along the road you
will meet Brother Hugh.

The world is original. It is 79 written pieces, about 78,000 words: cities, ruins, gods,
factions and the trouble brewing between them. The game master opens only the pieces your story has
reached.

## How it plays

1. **Real rules.** The open fifth-edition rules (System Reference Document 5.2.1), trimmed for one
   player.
2. **Real dice.** A script rolls them and every roll is saved. Nobody imagines a result, including
   the game master.
3. **A screen.** You see your hero's rolls. The other side of the screen stays hidden, the way it
   does at a real table.
4. **A campaign that remembers.** Every turn is written to your saved game: your character sheet,
   the people you met, the business you left unfinished. One page is written in code, so the story
   is not spoiled if you peek.
5. **A world that moves without you.** Troubles grow while you are busy somewhere else.

## Install

```
      ____________
     |  HOPSTONE   >
     |____________/
          ||
          ||        o
  ~ ~ ~ ~ || ~ ~ ~ /|\ ~ ~ ~ ~ ~ ~  the ford
          ||       / \
```

You need a paid Claude plan. I play on Opus at medium effort.

1. Download the newest `seven-empires-deep-<version>.zip` from
   [Releases](https://github.com/AaronRoeF/seven-empires-deep/releases/latest). Do not unzip it.
2. In a browser, open claude.ai/customize/plugins/yours. Choose Add, then Upload plugin, and pick
   the zip.
3. In Claude's settings, let Claude run code (for the dice) and make and edit docs (for your saved
   game). If one is off, the game will tell you.
4. Open a new chat and type: `Brother Hugh says the hardest part is to begin. I'm ready.`

To come back another day, open a new chat, paste the link the game gave you and say "continue".
To update, remove the old one and upload the newer zip the same way. Your saved game carries over.
What changed in each version is in [`CHANGELOG.md`](CHANGELOG.md).

## Tell me what's wrong with it

Feedback takes about as long as a sigh.

1. **In the game.** Type `feedback:` and say it. `feedback: that fight dragged.` The game saves the
   note and carries on. When an episode ends it hands you one link. Tap it, your notes are already
   written into an email, hit send.
2. **Here.** Open an [issue](https://github.com/AaronRoeF/seven-empires-deep/issues). One line is plenty.
3. **Pull requests are welcome.** By opening one you agree that I may use and ship your change as
   part of the game.

Blunt beats polite.

## How much work is in this

- Seventeen days, 93 commits, seven versions.
- The design was red-teamed from eight angles before any of the game was built.
- About 5,000 lines of scripts, held to account by 969 automated tests.
- A saved game from every released version is kept and replayed against each new build. A build
  that breaks a game in progress fails its tests.
- Claude played it first. Practice games with a second Claude as the player found ten faults in the
  game master's text before a person ever sat down.
- Then we played it, my son and I.

This is a personal project my son and I have been building, with Claude Code.

## License

Copyright © 2026 Aaron Fulkerson. All rights reserved. You may download the game and play it
for your own enjoyment. Ask before you copy, share, sell or change it.

The rules text comes from the System Reference Document 5.2.1 and stays under its own license,
CC BY 4.0. The credit is in [`plugin/ATTRIBUTION.md`](plugin/ATTRIBUTION.md).

A long campaign that remembers you, in a world that does not wait. The hardest part is to begin.
