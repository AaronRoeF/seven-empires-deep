> ⚠️ **Warning: this game is addictive.** "One more scene" is a lie you will tell yourself.
> Plan your evening accordingly.

# Seven Empires Deep

A solo fantasy role-playing game. It installs as a plugin in Claude, and Claude is the game master.

<img src="docs/img/seven-empires-map.jpg" alt="One player's map of the Wheel and the coast" width="560">

*One player's map from their own campaign: eight cities around a dead capital, with green where their
hero has been. New Liberty and Freeventh are Old Tavers and Maroveth, renamed by the player who took
them.*

You type what your hero does. The game master tells the story, rolls real dice and saves your
campaign to a document in your own Claude account.

[Install](#install) is five steps. The write-up is
[on my blog](https://aaronfulkerson.com/2027/01/01/seven-empires-deep/), with a
[copy here](docs/seven-teasers.md).

## Why

I checked out three different solo-play RPGs on iOS. One was good. Two were not. All were very
expensive. So I built this. And it's pretty amazing.

You have a well-developed game world with 12,000 years of history, prebuilt lore and gods, but how
you play is up to you.

## The world

The country is called the Wheel: eight free cities on the rim, and roads to a dead capital at the
hub. You can walk to the capital any day, and walking back is the hard part.

Seven empires have held this ground. The last fell three centuries ago, and its roads, laws and
debts are still there. The gods are real and act only where invited, so they recruit. You start at a
river ford with a sword and a few coins. Your hero picks up companions along the way. Everyone has
a party or dies alone.

<img src="docs/img/seven-empires-tinnick.jpg" alt="Plan of Tinnick" width="270"> <img src="docs/img/seven-empires-bregdur.jpg" alt="Plan of Bregdur" width="270">

*Tinnick, the gnome city of locks, and Bregdur, the dwarf city called the Stair.*

The world is original: 81 written pieces, about 80,000 words.

## How it plays

1. **Real rules.** The open fifth-edition rules (System Reference Document 5.2.1), trimmed for one
   player.
2. **Real dice.** A script rolls them and saves every roll.
3. **A screen.** You see your hero's rolls. The game master's side stays hidden.
4. **A saved campaign.** Every turn is written to your saved game, so you can stop tonight and pick
   it up next week. One page is in code, so a peek doesn't spoil the story.
5. **A world that moves without you.** Troubles grow while you are busy somewhere else.

## What it costs

The game is free. You pay for Claude. I play on Opus, which is not on the free plan. Claude Pro is
the lowest plan that has it: $20 a month, or $17 a month billed yearly. Usage limits apply.

## Install

Install takes one to two minutes and no coding. You do it once, in a browser, and after that the
game plays anywhere you have Claude.

1. **Download**
   [seven-empires-deep-0.7.0.zip](https://github.com/AaronRoeF/seven-empires-deep/releases/download/v0.7.0/seven-empires-deep-0.7.0.zip)
   and leave it zipped.
2. **Open your Claude plugins page:**
   [claude.ai/customize/plugins/yours](https://claude.ai/customize/plugins/yours).
3. **Choose Add, then Upload plugin,** and pick the zip.
4. **Open a new chat.** Choose the Opus model and set effort to medium, which works fine. It would
   probably work well on low, but I haven't test played that.
5. **Type:** `Let's play Seven Empires Deep.`

It worked if the game offers you three ways to start.

If something is in the way:

- **No Upload plugin on the menu.** You are probably on a work or team account. Use a personal one.
- **The game says it cannot roll dice or save.** It names the setting to switch on: running code
  for the dice, or making and editing docs for your saved game.

## Come back another day

Open a new chat, paste the link the game gave you and say "continue".

## Upgrade

Download the newest zip from
[Releases](https://github.com/AaronRoeF/seven-empires-deep/releases/latest) and upload it the same
way. Take the file whose name starts with `seven-empires-deep` and skip the two called Source code.
If two copies show afterward, delete the older one. Then open a new chat, paste your saved game's
link and say "continue". Your saved game carries over.

What changed in each version is in [`CHANGELOG.md`](CHANGELOG.md).

## Feedback

1. **In the game.** Type `feedback:` and your note. When an episode ends, the game gives you a link
   that opens an email with your notes already written.
2. **Here.** Open an [issue](https://github.com/AaronRoeF/seven-empires-deep/issues). One line is
   plenty.
3. **Pull requests are welcome** if you want to contribute. By opening one you agree that I may use
   and ship your change as part of the game.

## How much work is in this

Counted at the first public release, version 0.6.0:

- Seventeen days, 93 commits, seven versions.
- The design was red-teamed from eight angles before the game was built.
- About 5,000 lines of scripts, checked by 969 automated tests.
- A saved game from every released version is replayed against each new build. A build that breaks
  a game in progress fails its tests.
- Practice games with a second Claude as the player found ten faults in the game master's text.
  Then my son and I played it.

This is a personal project my son and I have been building, with Claude Code.

## License

Copyright © 2026 Aaron Fulkerson. All rights reserved. You may download the game and play it
for your own enjoyment. Ask before you copy, share, sell or change it.

The rules text comes from the System Reference Document 5.2.1 and stays under its own license,
CC BY 4.0. The credit is in [`plugin/ATTRIBUTION.md`](plugin/ATTRIBUTION.md).
