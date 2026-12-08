# Naomi's Editing Cookbook

<p>
  <img src="assets/previews/textbehind.gif" width="150" alt="Text behind: a big title tucked behind your head">
  <img src="assets/previews/topimages.gif" width="150" alt="Top images: pictures across the top with you cut out in front">
  <img src="assets/previews/printcutaway.gif" width="150" alt="Print cutaway: you as a dot-print cut-out with big words">
  <img src="assets/previews/photobehind.gif" width="150" alt="Photo behind: proof photos pop in behind your head">
  <img src="assets/previews/gridmat.gif" width="150" alt="Grid mat: your clip as a card on a cutting mat">
</p>

Tasteful edits for creators. Eleven free editing recipes for your AI (Claude Code, ChatGPT Codex or any AI that can run commands on your computer) that edit like a real editor would: one effect at a time, no bouncing captions, no pop-ups everywhere. Preview, customise and copy prompts at [naomimetzger.com/cookbook](https://naomimetzger.com/cookbook).

## Start here: your first video

New to editing with AI? Paste this into Claude Code (or Codex) first. It checks your tools, makes a tidy project folder, installs the recipes, learns your taste one question at a time, and sets the rules that keep edits from looking like AI. It doesn't edit anything yet.

```text
help me set up for editing my first short-form video with you. go one step at a time, ask me one question at a time, and show me pictures (stills, boards) instead of long descriptions. don't edit any video yet.

1. tools
check if i have python 3.11+, ffmpeg and whisper (free offline speech-to-text). tell me what's missing and ask before installing anything. check my free disk space. if it's under 10 GB, warn me before we start.
then add a setting that stops any render when free space is under 5 GB. a full disk can crash the computer mid-render.

2. folder
make a folder called my-reels with:
- CLAUDE.md (my rules, which you read every time)
- TASTE.md (my taste, which grows every time i approve or reject something)
- references/ (reels i like)
- footage/raw, footage/broll, footage/proof, footage/sounds
- reels/ (one folder per video, e.g. reels/2026-12-01-first-reel, each with its own pieces, roughs, final and notes.md)

3. recipes
install the editing recipes from https://github.com/naomimetzger/cookbook into my skills, then tell me how to use them in three lines.

4. my taste (ask these one at a time, then save the answers to TASTE.md)
- who am i, and who is my audience? any words i never want used?
- send me 1-3 reference reels i love. download them, find every cut, and tell me the text style (font, size, position, case), caption style and sound.
- which fonts? max two: one big for hooks and key lines, one small for captions. if i don't know, match my reference.
- caption style: where on screen, how many words at a time, case.
- sound effects: do i have a library? keep them few and only on moments that matter.
- what makes an edit look cheap to me?

5. how we work (save this in CLAUDE.md)
- still first, then a half-size rough, then full quality only when i say "HQ".
- when footage comes in, make small 720p copies for roughs. use the originals only for HQ. never change my originals.
- build each video in pieces (one per line) so a note only rebuilds that piece. keep captions as a separate layer.
- cut from the sound, not the transcript times. cut in the breath, never inside a word.
- before cutting, list every spot that needs my ear (said twice, restarts, mumbles, long pauses) with times. i check them.
- for b-roll, send me the whole clip with the time on every frame. i pick the seconds.
- match b-roll colour to my main clip. convert iphone HDR clips to normal colour first. show me before and after stills.
- one effect per moment, plain talking in between. real proof only, never invent a number.
- change only what's in my notes. save every version as a new number, never overwrite.
- if a note could mean two things, ask me one question.
- check free disk space before every render.
- when i approve or reject something, add it to TASTE.md.

6. finish
turn on remote control for my new sessions so i can check roughs and send notes from my phone. if you can't switch it on yourself, tell me exactly where the switch is. remind me my computer must stay on, plugged in, with the lid open.
then show me the folder, a one-screen summary of TASTE.md, and the ONE next step: drop my raw clip (all takes in one clip is fine) into footage/raw.
```

Then cut your talking first, add one recipe per moment with plain talking in between, watch the rough on your phone, send all your notes in one message, and say "HQ" when you're happy.

## The recipes

| Preview | Recipe | What it does |
|---|---|---|
| <img src="assets/previews/bigwords.gif" width="160" alt="Big words preview"> | `/bigwords` | Huge words fill the frame, up to 3 at a time, each appearing exactly as you say it |
| <img src="assets/previews/midcaptions.gif" width="110" alt="Middle captions preview"> | `/midcaptions` | Small bold captions in the middle at chest height, one or two words at a time |
| <img src="assets/previews/slideup.gif" width="110" alt="Slide up preview"> | `/slideup` | You slide up into the top half while your pictures slide in below, with optional captions |
| <img src="assets/previews/titlestack.gif" width="110" alt="Title stack preview"> | `/titlestack` | A three-word title stacked perfectly in line, one word at a time, with your clip in a rounded card |
| <img src="assets/previews/clipsonwhite.gif" width="160" alt="Clips on white preview"> | `/clipsonwhite` | Clips on cream: phone clips appear one at a time in a row, every gap exactly equal |
| <img src="assets/previews/textbehind.gif" width="110" alt="Text behind preview"> | `/textbehind` | A big title tucked behind your head, for reel covers and hook titles, in bold caps or white lowercase |
| <img src="assets/previews/topimages.gif" width="110" alt="Top images preview"> | `/topimages` | One to three of your pictures across the top with you cut out in front, and a two-line title over your chest. A hook and its matching cover |
| <img src="assets/previews/printcutaway.gif" width="110" alt="Print cutaway preview"> | `/printcutaway` | On the line that matters, you become a moving dot-print cut-out on grid paper, with a pen ring round your head and big words landing as you say them. Made from your own footage |
| <img src="assets/previews/photobehind.gif" width="110" alt="Photo behind preview"> | `/photobehind` | Proof photos pop in behind your head on the words that need them, one per beat |
| <img src="assets/previews/gridmat.gif" width="110" alt="Grid mat preview"> | `/gridmat` | Your clip or photo as a card on a green cutting-mat grid (or blue, pink, cream, black) |
| <img src="assets/previews/imagepop.gif" width="110" alt="Image pop preview"> | `/imagepop` | Pictures of the things you name (logos, app icons, products, photos) pop into a neat row on cream paper, one at a time, each landing on its word |

These 11 recipes are free.

## Install

Just want the recipes? Paste this into your AI:

```
Install the editing recipes from https://github.com/naomimetzger/cookbook into my skills, then tell me how to use them in three lines.
```

Or copy the folders in `recipes/` yourself:
- Claude Code: `~/.claude/skills/`
- ChatGPT Codex: `~/.agents/skills/`
- Other AIs: put the folder anywhere and say "follow the recipe in this folder"

Works with Claude Code and ChatGPT Codex.

## Use

Type a recipe name, like `/bigwords` (or "use the bigwords recipe"), and give it your video. It asks a few quick questions, shows you a still first, and only renders when you say yes. **Customise and tweak each recipe, then copy your prompt, at [naomimetzger.com/cookbook](https://naomimetzger.com/cookbook).**

Tested on Mac. Windows and Linux are in beta: they should work, but tell me if something breaks. You need Python 3.11 or newer and ffmpeg. Each recipe checks what's missing and tells you how to get it, and asks before installing anything.

iPhone files are handled for you: HEIC photos, sideways photos and HDR video are converted to normal colour first, and your originals are never changed. Every render is saved under a new name, so nothing is overwritten.

Made by Naomi Metzger.

## Licence

Free to use on your own videos, including paid work. Not for resale. See [LICENSE](LICENSE).
