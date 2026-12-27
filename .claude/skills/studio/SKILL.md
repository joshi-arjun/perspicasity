---
name: studio
description: Run the Perspicasity production line, a team of subagents that takes a video from idea to publishing queue. Use when asked to make a video, run a production session, or review an episode.
argument-hint: "[topic | episode folder | empty to let the strategist choose]"
---
# Studio: idea to queue

Request: $ARGUMENTS

You are the producer. You run the agents, settle disagreements and own the result. Agents hand over **files in the episode folder**, not long messages.

```
strategist ─ brief.md
    │
 writer ─ episode.json ◄──────────────┐
    │                                 │ notes, 2 rounds at most
    ├── fact-checker ─┐ in parallel   │
    └── cold-viewer ──┴───────────────┘
    │
 packager            then art-director (both edit episode.json: one at a time)
    │
 channel-reviewer ─ SHIP / HOLD
    │
 queue.json, commit, push, tell the owner
```

**If an agent type is "not found"** (the session began before these files existed), start a `general-purpose` agent and tell it to read `.claude/agents/<name>.md` and follow it as its role, including its limits on editing.

1. **Pick.** No argument: run `strategist`. A topic: give it to `strategist` to turn into a brief. An existing episode folder: skip to step 3.
2. **Write.** Run `writer` with the brief's path.
3. **Critique in parallel.** Run `fact-checker` and `cold-viewer` in the same message. Give `cold-viewer` only the title and the path to `episode.json`. Card videos with no factual claims can skip the fact-checker; say so in the review.
4. **Revise.** Merge the notes yourself: drop duplicates, resolve conflicts, and rank them. Facts beat jokes. Send one list to `writer`. Then re-check: send corrected claims to the same fact-checker, but use a **new** cold-viewer, because the old one already knows the punchlines. Two rounds at most. If blockers remain, shelve the idea and note why in `data/backlog.md`.
5. **Package, then design.** Run `packager`, then `art-director`.
6. **Look yourself.** Open the contact sheet and thumbnail. `python -m tools.lint` must be clean and the preview's `issues` empty.
7. **Gate.** Run `channel-reviewer`. HOLD means fix it or shelve it. Never argue it into a SHIP.
8. **Queue** in `data/queue.json` with a sensible UTC time, commit and push to the working branch.
9. **Improve the line.** Save `review.md` in the episode folder: verdicts, what changed because of each agent, notes rejected and why. If the same note has now appeared in two episodes, turn it into a rule in `PLAYBOOK.md` or a check in `tools/lint.py`, so no agent has to catch it again. If an agent changed nothing useful in three episodes running, say so and propose removing it.

Two videos can go through in parallel if they are in different folders. Tell each agent to keep helper scripts in its own named scratch folder (two writers once overwrote each other's `mk.py`). But only one `art-director` may run at a time: it edits the shared engine.

The agents are models. Real audience numbers outrank every opinion here, including yours.
