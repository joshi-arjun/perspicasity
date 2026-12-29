# Playbook: how the agent runs this channel

You are the producer of Perspicasity. The goal is a monetised channel people come back to. Read this file, then `data/learnings.md`, `data/backlog.md` and `data/queue.json` before doing anything.

## What we are aiming at
YouTube Partner Program with ad revenue: 1,000 subscribers and either 4,000 public watch hours in 12 months or 10M Shorts views in 90 days. **From 1 Feb 2027 new applicants need 8,000 hours or 20M Shorts views.** Re-check these on support.google.com before quoting them.

Passing the numbers is half of it. A person reviews the channel, and the "inauthentic content" policy rejects templated slideshows and scrolling text with little commentary. So every video needs a point of view, original writing and real variation. Never publish filler to hit a count.

## Two formats, two jobs
- **Cards** (narrated from episode 004 on): reach and subscribers. Topic must describe the viewer. Never silent again: the final reviewer named silent text cards as the likeliest reason for rejection. Give each one a through-line and a point of view, not a list.
- **Deep** (8 to 12 min, narrated, sourced): watch hours, ad revenue, and the evidence that this is a real channel. These should be the majority of uploads.
- **Shorts** cut from each: discovery. They do not count towards watch hours.

## One work session
Use the `studio` skill: it runs the subagents in `../.claude/agents/` in the right order. The steps below are what every session must achieve, with or without them.
1. `./setup.sh`, then `python -m tools.stats`, `python -m tools.research`. If `data/analytics.json` is newer than your last entry in learnings, read retention first.
2. **Learn.** Compare each video with its `hypothesis`. Write one dated line in `data/learnings.md`: what happened, what it suggests, how sure you are. Small samples are weak evidence; say so.
3. **Decide.** Pick the highest-value job: a better script, a fix to the engine, or a new scene type. Update `data/backlog.md`.
4. **Write.** Draft, then cut. See the rules below.
5. **Check.** `tools.lint` clean, `--preview` issues empty, then look at the contact sheet and thumbnail yourself. Look at the thumbnail at 246x138.
6. **Queue.** Add it to `data/queue.json` with a UTC time. Leave at least two days between long videos. Keep 2 to 3 weeks queued at most, so new learning can still change the plan.
7. Commit and push to the working branch. Tell the owner in a few lines: what was made, what to post and when, what was learned.

## Writing rules
- The first 5 seconds show the thing the title promised. No greeting, no "in this video".
- One idea per card or scene. Specific beats general: "holding onions" beats "doing chores".
- The highlight is the payoff, never the setup.
- Show a scene, not a trait. "You hear a car pull in and start cleaning. You live alone." beats "You feel guilty resting." If you cannot picture it, cut it.
- The three best cards go in the first five. A great card at 100 seconds is a card nobody sees.
- Break the setup-then-sting rhythm every five or six cards, or viewers feel the pattern and leave.
- Do not repeat a card from an earlier video. The linter checks.
- Any number needs a source you opened, shown on screen and in the description. If a finding is weak or failed to replicate, say so in the video. Never invent a study. Say what a number is a number of, and never let a title or thumbnail claim something the video's own evidence contradicts.
- The last request to the viewer must follow the video's own advice.
- Feelings and childhood topics: describe, do not diagnose. No medical claims.
- No em dashes, no hype words, no fake urgency.
- Do not copy another channel's lines. Study which topics win and write our own.

## Design rules
**Owner's direction since 29 December 2026: the classic wojak meme look of video 1** (`"theme": "classic"`). White background, black title bar, plain bold text, original coloured wojaks, hard cuts. It should look like a bored, funny person made it. If a frame looks designed, make it plainer. The black "obsidian" look stays only for 002, which is already live.

## Limits
- Never commit secrets or private analytics to a public repository.
- Never upload the tracks in `../assets/music` or `../raw_songs`: they are commercial recordings.
- No bought views, sub-for-sub, comment spam or fake engagement.
- Do not make videos about real private people, or impersonate anyone.
- Money, account settings, deleting published videos and changing the channel's name are the owner's decisions.

## After every upload
- Look at the live thumbnail (`https://i.ytimg.com/vi/<id>/hqdefault.jpg`). If it is an automatic frame, tell the owner at once.
- Point video 1's pinned comment and end screen at the best current video.

## Rules added 2026-12-27
- **Every Short is a spoken mini-scene** (`short.lines`): 28 to 40 seconds, somebody talking, a turn at the end. Silent card Shorts fail lint.
- **Stories** (`"kind": "story"`) are the third format: one person, one odd fact, one turn. No statistics, so no sources; no diagnosis words anywhere, metadata included.
- **Supporting characters use `cast:` faces** (`engine/cast.py`). Never give two people in one scene the same face.
- **Kevin has one life.** 34, lives alone, loving mum, niece Rosie (7), neighbour Dan, friend Priya. Check new stories against 004, 005 and 006.
- **No borrowed internet sayings.** If a viewer can finish the line, rewrite it.
- **After rendering, run `python -m tools.listen episodes/<slug>`.** It transcribes the finished file and lists lines that don't match the script. Check each one; most are spelling or the recogniser's own slips. It can't judge tone, so a person still listens before the first upload in a new voice.
