---
name: produce
description: Produces a round of ads – asks per module whether to generate it or use the user's files, records voice-over in batches, renders generated modules from product screens, frames the user's footage, then assembles every hook × meat × CTA combination in every format with one music bed and burned-in captions, and checks the result. Use when someone says "make the ads", "render the round", "/produce", or after the scripts are approved.
---

# Produce

`PLUGIN` = two levels above this skill's base directory. Run tools from the project folder as
`python "<PLUGIN>/tools/<tool>.py"`. Input: approved modules in `ads/matrix.csv` with `ads/modules/<id>/notes.md`
and `voiceover.txt` (from the `script` skill), `ads/config.json` (`formats`, `voiceover`, `music_default`).

## 1. Generate or your files? (ask before any work)
Show the approved modules in a table and ask the user, per module or for a whole group (e.g. "all hooks"):
- **generate**: AI voice-over + product screens animated by the engine,
- **your files**: they put footage in `ads/incoming/` (talking head, testimonial, screen recording, UGC, finished
  clips) and say which file is which module,
- **mixed**: e.g. their recording as the meat, generated hooks and CTA.
Write the answer into `matrix.csv -> source` (`generate` / `user`). Testimonials are always `user`.
Recordings of a person with a code card before each take: `python "<PLUGIN>/tools/teardown.py" ads/incoming/<folder>
--no-ai` gives a contact sheet per file; read the cards on it to match files and takes to modules, and ask the user
which take is best when it is not clear. Captions come from the text, so ask which lines were reworded in the
recording and use the words actually said (`footage.py --text`, and update `voiceover.txt` / the scripts). When the whole pool was recorded, give the user a pick list (module → its
takes, with file and time) before rendering; set the picked rows `approved`, the rest `rejected`, and `plan.custom`
to the picked numbers (`matrix.py check`), then render only the picked modules.

## 2. Voice-over for generated modules (batches)
The free Gemini tier allows about 10 TTS requests a day, so modules are recorded together:
1. `python "<PLUGIN>/tools/vo_batch.py" script --kind hook` (then `--kind meat`, `--kind cta`) → `ads/.cache/vo/batch-N.txt`.
2. For each batch: `python "<PLUGIN>/tools/tts.py" ads/.cache/vo/batch-N.txt`. A take whose transcript does not match
   the script is rejected: record again (next day if the quota is gone) or ask the user to record it.
3. `python "<PLUGIN>/tools/vo_batch.py" split ads/.cache/vo/batch-N.wav` → `modules/<id>/voiceover.wav + .json`.
   If the line count does not match, listen to the take and fix it before going on.
`voiceover.mode = manual`: the user records each module (one sentence per line, short pauses); then
`python "<PLUGIN>/tools/tts.py" --split <wav> <txt>` gives the line timings.

## 3. Generated modules
For each: `ads/modules/<id>/spec.js` from `ads/modules/_template/spec.example.js` and the scene list in
`<PLUGIN>/engine/template.js` (header comment). Rules:
- Hook: one scene (`hook`, `screen` or `cards`), 3–8 s (the grab in the first 1–3 s), the headline is the on-screen text from the script; the first
  frame must already show the message (no fade from empty).
- Meat: the scenes from the script, line by line, on the real product screens (`ads/ui/`).
- CTA: one `final` scene with the CTA text and URL text; the end card holds at least 2 s.
- Same music block in every module of the round: `music: { file, bpm, drop: 0, offset: <a bar start in the track> }`
  (BPM and bars from `python "<PLUGIN>/tools/beats.py" ads/music/<track>`), and `end: 'g:<multiple of 8>'`, so every
  module is whole bars long and every cut in the ad lands on a bar. Animate on the beat with `hits` / `partHits`.
- Check frames before rendering: `python "<PLUGIN>/tools/render.py" ads/modules/<id> --stills 0.2 1.5 …`, look at
  them (text cut off, empty frame, overlaps) and fix.
- Render: `python "<PLUGIN>/tools/render.py" ads/modules/<id>` (all formats in `config.json -> formats`).

## 4. The user's footage
`python "<PLUGIN>/tools/footage.py" ads/incoming/<file> --id <module> --from <s> --to <s> [--fit crop|blur]
[--text "what is said"]`. `crop` fills the frame (talking head), `blur` keeps the whole picture (screen recording,
landscape clip). Check a frame of each format for faces or text cut off; switch to `blur` if needed. The clip's own
sound is kept as the module's voice.

## 5. Assemble every combination
1. `python "<PLUGIN>/tools/matrix.py" check` (must be OK), then `python "<PLUGIN>/tools/matrix.py" combos <round>`.
2. A quick look first: `python "<PLUGIN>/tools/assemble.py" <round> --limit 3 --preset veryfast`. Extract frames
   around the cuts (manifest.csv -> cuts) and check: captions readable and clear of the product UI, no black frames,
   voice clear over the music, nothing cut mid-word.
3. All: `python "<PLUGIN>/tools/assemble.py" <round>` → `ads/ads/<round>/<ad_name>.mp4` + `manifest.csv`
   (-16 LUFS, captions burned in; `--captions srt` keeps them as separate files instead).
4. Send the user 2–3 sample ads (different personas, awareness levels and formats) and the manifest summary: number of ads,
   lengths, music. Fix what they ask for; a fix in a module needs only that module re-rendered and its ads
   re-assembled (`--only <id>`).

Nothing is uploaded to Meta in this skill. Next: `launch` (uploads and creates everything paused, switches it on
only after the user's OK with the amount). The user can also upload the files from `ads/ads/<round>/` in Ads Manager
themselves, using `manifest.csv` for ad names and URLs.
