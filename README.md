# Playable Chaos for Dissidia 012 (recomp)

Normal Chaos, the final boss, as a playable character in the [Dissidia 012 native build](https://github.com/schindlershadow/dissidia):
8 brave attacks and 5 HP attacks (Darkflame Talon, Earthwalker, Earthcrusher, Onslaught, Darkflame Fang, Darkflame Blast, The Fall,
Negashock; Condemn, Scarlet Rain, Divine Punishment, Soul of Oblivion), his own model, voice and portrait.

## Install

You need the game from release **v0.1.34 or newer**. Nothing to run:

1. Download `DissidiaChaos-<version>.zip` from the [Releases](https://github.com/schindlershadow/dissidia-chaos/releases) page. Don't unzip it.
2. In the game: *Settings > Mods > Install Mod (.zip)*, pick the zip.
3. Start the game again. Chaos is on the Quick Battle character select, after the retail characters.

*Settings > Mods* has a row for him: turn it off to take him out (next start), or delete the `mods/chaos` folder. Installing a newer zip
updates him in place. He works together with other character mods: the game gives each added character its own slot at start.

**Multiplayer:** both players need Chaos installed and on (nothing in the game checks that; a player without him has no Chaos and the
match will desync or fail to load), and the same game version and character mods.

## What is in it

- Body, voice and moves are the boss' third form, the most complete of the three. `tools/make_objx.py` gives Demonsdance's slot an
  animation, clears boss-phase tags on Earthcrusher's steps and lowers `KICK_2` (The Fall) from 30 to 16. Demonsdance and the Utter Chaos
  pieces are left out.
- `tools/make_hud.py` frames his portrait as a compact HUD cut-out that clears the HP bar and the EX gauge.
- The menu pictures (character select tile, slide-in, logo) are Feral Chaos's.
- Known gaps: **EX Burst** (the boss has none; untested), victory pose and camera, alternate costumes are the same body.
  Details and measurements: [docs/chaos.md](docs/chaos.md).

The mod folder is in the recomp's installed-mod format (`mod.json` + `install/`, with a slot-less roster line, `menu_add/` and
`abilities.add`): see [docs/chaos.md](docs/chaos.md).

## Making a release (maintainer)

```
./package.py --game ~/Games/Dissidia012
```

builds Chaos from your own game (`disc0/` and the game's `tools/`, v0.1.34 or newer; `--tools DIR` for a source checkout's
`games/dissidia/tools`) and writes `dist/chaos/` and `dist/DissidiaChaos-<version>.zip` (+ `.sha256`). `--into DIR` also puts the folder
into a mods folder to test it, `--art DIR` uses your own `chaos_head.png`, `chaos_full.png`, `chaos_logo.png` for the menus.
`run.sh` starts the game with the settings used while testing.

The zip contains files built from the game disc (the boss' model, costume data, voice bank and move set, changed). The scripts and
text in this repository are MIT licensed (see `LICENSE`).
