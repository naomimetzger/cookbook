---
name: imagepop
description: Image pop recipe from the editing recipes library. One to five images (logos, app icons, products, photos, cut-outs) pop into a neat row on a cream paper page, one at a time, each landing on the word that names it, with equal gaps and a soft shadow. It transcribes the speech for the timing (free, offline) and keeps the clip's own sound. Works on a talking video (the page cuts in for the moment, then back to you) or on a voiceover. Use when someone types /imagepop, or asks for "images popping in", "logos popping in", "app icons appear as I say them", "show the things I mention", "pictures pop up one by one", "tools I use popping up" or "a row of images timed to my voice".
---

# /imagepop

The pictures of the things you name pop into a row, one by one, each on its word. Each one rises in fast from just below its place, comes into focus in a third of a second, and settles straight with a long soft landing. Equal gaps, a soft warm shadow so it sits on the paper, nothing else.

## The choices (plain words → options)
- **Images:** 1 to 5, left to right, each with the word it lands on: `--image pic.png@technical`. A phrase lands on its first word (`--image pic.png@"editing apps"`), `#2` picks the second time a word is said (`@so#2`), and a number is an exact time (`@4.3`). Logos, app icons, product shots, photos or cut-outs all work. PNGs with a see-through background look best. A square picture with no see-through parts gets rounded corners like an app icon (`--corner 0` keeps it square); any other shape keeps its own shape.
- **Page:** cream paper with fine grain (default, `--bg page`). A real paper picture looks best: `--bg their-paper.jpg` (their own file, or a texture they download themselves; never ship texture files with the recipe). Or a colour (`--bg "#F6EFE0"`), which gets the same fine grain so it never looks flat. Or `--bg video`: the images sit over the video itself (no page).
- **Size:** `--size` (0.315 of the frame's short side, shrunk so the row fits). **Gap:** `--gap` (0.32 of an image). **Row height:** `--y` (0.45 portrait, 0.435 wide, a touch above centre).
- **Motion:** `--tilt` (5 degrees, straightens as it lands; 0 = none), `--shadow` (0.28; 0 = none), `--push` (a slow 4% push in on the page; 0 = still; never on the video). `--steps 12` makes the motion move in held steps, 12 a second, for a stop-motion feel (default smooth).
- **When:** the page cuts in in the breath before the first image's phrase and cuts back at the end of the last image's sentence, so the moment lasts to the end of the sentence. Change it with `--from` / `--to` (seconds or a word).
- **Shape:** a video keeps its own shape (portrait or wide). A voiceover makes a portrait clip (`--shape wide` for 16:9).
- **Sound:** always the clip's own sound, untouched.

## If started with no details (wizard)
If the user just types `/imagepop` (or asks for it without details), don't guess. Run a short wizard:
1. Say in one line what this recipe does, then say: "You can also paste the ready-made prompt from the gallery to skip these questions."
2. Ask the choices in `prompt.md` (in this skill's folder) one short message at a time, in plain words, always offering the default. Start with the video (or voiceover), then each image and the word it lands on.
3. Skip anything they've already told you. Accept "default" or "you choose" and use the defaults.
4. When you have the answers, repeat them back as the filled-in prompt from `prompt.md`, then carry on with the Steps below (still first, then ask before rendering).

## Setup (any computer)
Works on Mac, Windows and Linux. Before the first run, check what's needed:
`python3 <skill-dir>/scripts/check_setup.py ffmpeg pillow numpy faster-whisper`
- On Windows, type `python` instead of `python3` in every command.
- If something is missing, it prints the right install command for that computer. Ask the user before installing anything; Python packages install with `--install`.
- Speech-to-text runs offline with faster-whisper and prints the language it hears. If a model is missing, the script stops and names it and its size: ask the user, then rerun with `--allow-download`. If it can't tell the language, ask, then add `--language es` (or fr, pt…).
- Use a Python that has Pillow (on some Macs plain `python3` doesn't, so run check_setup.py first).

## Steps
1. Ask for the video or voiceover and the images, each with the word it lands on. Use real files they give you; never draw or mock up a logo or picture. Each image must match what's said at that moment.
2. Free disk space is checked by the script (it stops under 2 GB).
3. Make a still first. It needs no permission, and it transcribes the whole part being made (use the same `--start`/`--length` you'll render), so choose a time after the last image lands:
   `python3 <skill-dir>/scripts/imagepop.py INPUT imagepop_still_v1.png --image A.png@word1 --image B.png@word2 --still 6 [--hint "brand names"]`
   It prints "Words heard:" and a "Plan:" line with each image's word and time. Show the still and the plan. Brand names are often misheard: check them.
4. **Fixing words:** rerun with `--hint "the right words"`, or fix the spelling in `OUTPUT.words.json` (keep the times) and add `--words that-file.json`.
5. Ask before any video render. When they say yes, make a half-size rough with the same settings plus `--rough`.
6. Do the full-size render only after they approve the rough.
7. Never overwrite a file (the script refuses). Each new version gets the next number (v2, v3…). Every output comes with a `.settings.txt` holding the plan and the exact command.

## Rules
- One effect on its own. No stars, scribbles, captions or sounds added unless the user asks for that exact combination.
- At most 5 images, one row, each on its own word, left to right in the order they're said. If two words are too close (under 0.15 s), it stops: pick other words.
- The row holds to the end of the sentence, then cuts away all at once. No staggered exits.
- Keep the row out of the app buttons (portrait: between 14% and 75% of the height, side margins 12%). With `--bg video`, check the still: the row must never cover the face.
- Their computer may be low on RAM and disk, so the encoder uses 2 threads. Don't run renders side by side.
