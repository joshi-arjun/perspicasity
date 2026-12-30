# Perspicasity studio

Turns a script into a finished YouTube video, a vertical Short, a thumbnail, captions and a description. No paid services.

```bash
./setup.sh
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name --preview
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name --short
```

**Staging a Short.** Each line in `short.lines` may carry `"look"`: `frame` (default, with the player bar), `face`, `lie`, `phone`, `feed`, `ring`, `profile`, `two`, `split`, `list`, `object` or `type`. The fields each look takes are listed at the top of `engine/shorts.py`, and its drawn things are in `OBJECTS` there. Pick looks to suit the story: no two Shorts share a sequence, a first frame or a last picture, and `cap` may trim the on-screen words when a bubble carries the rest.

**Staging a long video.** `"type": "stage"` is one full-frame picture instead of a portrait and a card, for moments that are physical. It takes a `set` (kitchen, landing, stairwell, cutaway, upstairs, flat, floor, boards, doorway, bus, office, cafe, post, party, plain), a `put` list of people and things from back to front, small `moves` and `jolts` tied to beats, and at most one short line on screen. `shots` cuts between pictures inside one scene. The fields are at the top of `engine/stage.py`; its things are in `THINGS`, and many are the Shorts' own drawings. A scene with a `code` keeps its silver plate over the picture. Keep portraits for the moments a face carries. Examples: episodes 004 and 008.

`--preview` takes under a minute and gives a contact sheet, thumbnail and quality report. Files land in the episode's `out/` folder.

| Where | What |
|---|---|
| `episodes/` | One folder per video. `episode.json` is the whole video. |
| `engine/` | Drawing, scene layouts, voice, music, mixing, checks |
| `palettes.json` | Colours |
| `tools/research.py` | Finds topics that beat their own channel's norm |
| `tools/stats.py` | Our public numbers over time |
| `tools/lint.py` | Script checks: reused cards, filler, unsourced numbers |
| `tools/reading_script.py` | Prints a script to read aloud into a phone |
| `tools/narrate.py` | Cuts the owner's phone recording into script lines; then build with `--voice me` |
| `tools/new_cards.py` | Plain text script to card episode |
| `tools/publish.py` | Uploads `data/queue.json` through GitHub Actions |
| `PLAYBOOK.md` | How the agent runs the channel |
| `SETUP.md` | The one-time steps only the owner can do |

**Licences.** Voice: Kokoro-82M (Apache-2.0). Music: generated here from our own MIDI, played with FluidR3 GM (MIT). Fonts: Google Fonts (OFL) and DejaVu Sans Bold (Bitstream Vera licence, free to use). Characters: AI-assisted edits of the Wojak meme face, made with `../generate_sprites.py` from `../base_wojak.png`; the meme's drawing is not ours, and the origin of that base file still needs confirming by the owner. Nothing in this folder uses the tracks in `../assets/music` or `../raw_songs`.
