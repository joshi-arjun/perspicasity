# Perspicasity studio

Turns a script into a finished YouTube video, a vertical Short, a thumbnail, captions and a description. No paid services.

```bash
./setup.sh
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name --preview
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name
.venv/bin/python -m engine.build episodes/005-feelings-without-a-name --short
```

**Staging a Short.** Each line in `short.lines` may carry `"look"`: `frame` (default, with the player bar), `face`, `lie`, `phone`, `feed`, `ring`, `profile`, `two`, `split`, `list`, `object` or `type`. The fields each look takes are listed at the top of `engine/shorts.py`, and its drawn things are in `OBJECTS` there. Pick looks to suit the story: no two Shorts share a sequence, a first frame or a last picture, and `cap` may trim the on-screen words when a bubble carries the rest.

`--preview` takes under a minute and gives a contact sheet, thumbnail and quality report. Files land in the episode's `out/` folder.

| Where | What |
|---|---|
| `episodes/` | One folder per video. `episode.json` is the whole video. |
| `engine/` | Drawing, scene layouts, voice, music, mixing, checks |
| `palettes.json` | Colours |
| `tools/research.py` | Finds topics that beat their own channel's norm |
| `tools/stats.py` | Our public numbers over time |
| `tools/lint.py` | Script checks: reused cards, filler, unsourced numbers |
| `tools/new_cards.py` | Plain text script to card episode |
| `tools/publish.py` | Uploads `data/queue.json` through GitHub Actions |
| `PLAYBOOK.md` | How the agent runs the channel |
| `SETUP.md` | The one-time steps only the owner can do |

**Licences.** Voice: Kokoro-82M (Apache-2.0). Music: generated here from our own MIDI, played with FluidR3 GM (MIT). Fonts: Google Fonts (OFL). Characters: AI-assisted edits of the Wojak meme face, made with `../generate_sprites.py` from `../base_wojak.png`; the meme's drawing is not ours, and the origin of that base file still needs confirming by the owner. Nothing in this folder uses the tracks in `../assets/music` or `../raw_songs`.
