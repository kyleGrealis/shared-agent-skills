---
name: talk-cleanup
description: Agent-driven post-production cleanup for OBS conference talks, demos, and screen recordings using local noise suppression (deep-filter), loudness normalization (ffmpeg), OS-native Whisper transcription (whisper-ctranslate2 on Linux, mlx_whisper on macOS), human-reviewed TSV cut lists, and an interactive review.html deck.
user-invocable: true
disable-model-invocation: false
argument-hint: "<path-to-recording> [optional focus: audio-only | captions | full-cut | short-clip]"
arguments: target
---

# Talk Cleanup (`/talk-cleanup`)

Clean up OBS conference talks, technical demos, and screen recordings locally without a paid editor. Keep the raw recording untouched, separate editorial decisions (`cuts.tsv`) from rendering (`ffmpeg`), and always verify a short sample before exporting the full video.

---

## 1. OS-Specific Tooling & Preflight

Detect the host OS (`uname -s` / `uname -m`) and verify required binaries before running any pipeline step.

| Role | Linux (`x86_64`) | macOS (`darwin-arm64`, Apple Silicon) |
| :--- | :--- | :--- |
| **Media Engine** | `ffmpeg` (`sudo pacman -S ffmpeg` / `apt install ffmpeg` / `dnf install ffmpeg`) | `ffmpeg` (`brew install ffmpeg`) |
| **Noise Suppression** | `~/.local/bin/deep-filter` (`deep-filter-0.5.6-x86_64-unknown-linux-musl`) | `~/.local/bin/deep-filter` (`deep-filter-0.5.6-aarch64-apple-darwin`) |
| **Transcription** | `whisper-ctranslate2` (`uv tool install --python 3.12 whisper-ctranslate2`) | `mlx_whisper` (`uv tool install --python 3.12 mlx-whisper`) |

(Intel Macs: use `deep-filter-0.5.6-x86_64-apple-darwin` and `uv tool install --python 3.12 whisper-ctranslate2`.)

### Preflight Check

```bash
command -v ffmpeg deep-filter && (command -v whisper-ctranslate2 || command -v mlx_whisper)
```

If any binary is missing, stop and report the exact one-time install command for the current OS rather than improvising partial runs.

---

## 2. Non-Destructive Workspace Layout

Never overwrite, move, or delete the source recording. Create a sibling working folder `<stem>-work/` next to the source file (unless the user specifies another directory):

```text
<stem>-work/
  raw_48k.wav           # extracted 48 kHz mono audio for DeepFilterNet3
  denoised/raw_48k.wav  # DeepFilterNet3 denoised output
  clean_48k.wav         # denoised + loudnorm audio track
  clean_48k.json        # word-level timestamps
  clean_48k.srt         # initial captions from full recording
  cuts.tsv              # human-reviewable edit decision list
  sample.mp4            # 20-30s preview across first cuts
  review.html           # interactive A/B audio + cuts.tsv review deck
```

Final approved outputs are saved outside `<stem>-work/` next to the source recording with a descriptive filename.

---

## 3. Workflow Phases

### Phase 1: Audio Cleanup & Loudness

1. Extract 48 kHz WAV (DeepFilterNet3 requires 48 kHz input):
   ```bash
   ffmpeg -y -i "<source>" -vn -ar 48000 -ac 1 "<workdir>/raw_48k.wav"
   ```
2. Denoise with DeepFilterNet3 into a separate subdirectory (`-o "<workdir>/denoised"`) so `raw_48k.wav` is preserved instead of overwritten in place:
   ```bash
   mkdir -p "<workdir>/denoised"
   deep-filter "<workdir>/raw_48k.wav" -o "<workdir>/denoised"
   ```
3. Normalize speech loudness to broadcast/YouTube standard (`-16 LUFS`, `-1.5 dBTP`):
   ```bash
   ffmpeg -y -i "<workdir>/denoised/raw_48k.wav" \
     -af "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11" \
     -ar 48000 -ac 1 "<workdir>/clean_48k.wav"
   ```

If the user asked for `audio-only`, mux `clean_48k.wav` back onto the original video stream without re-encoding video (`-c:v copy -c:a aac -b:a 192k`), print the exact output path, and stop.

### Phase 2: Transcription & TSV Cut List

1. Run OS-native Whisper with word-level timestamps:
   - **Linux (`x86_64`):**
     ```bash
     whisper-ctranslate2 "<workdir>/clean_48k.wav" \
       --model large-v3-turbo \
       --device cpu \
       --compute_type int8 \
       --word_timestamps True \
       --output_format all \
       --output-dir "<workdir>"
     ```
   - **macOS (`darwin-arm64`):**
     ```bash
     mlx_whisper "<workdir>/clean_48k.wav" \
       --model mlx-community/whisper-large-v3-turbo \
       --word-timestamps True \
       --output-format all \
       --output-dir "<workdir>"
     ```
2. Read the transcript and write `<workdir>/cuts.tsv` with tab-separated columns:
   ```tsv
   start	end	action	notes
   00:00:00.00	00:00:14.20	cut	Pre-roll and mic check
   00:00:14.20	00:04:32.80	keep	Intro and motivation
   00:04:32.80	00:04:41.50	cut	False start on live demo
   00:04:41.50	00:18:10.40	keep	Live demo through closing
   ```
3. **Editorial Rules:**
   - Separate housekeeping, mic checks, long dead air (>2.5s), and explicit retakes into `cut` rows so the user decides what stays.
   - Always preserve complete opening thoughts and natural endings; never clip mid-word or cut off breath decays.
   - Pad kept segments by ~`0.15s` lead-in and `0.20s` tail-out when adjacent to a cut.
   - Present the `cuts.tsv` table and total trimmed duration to the user for approval or tweaks before rendering.

### Phase 3: Sample-First Verification & Interactive Review Deck

Before rendering a full talk, export a 20-30s `<workdir>/sample.mp4` spanning the first 1-2 cuts using the exact filter graph planned for the final render:
- Re-encode video at cut boundaries with constant frame rate (`fps=30`, `-c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p`) so variable-frame-rate screen recordings never drift or freeze on keyframes.
- Apply short audio crossfades (`acrossfade=d=0.04:c1=tri:c2=tri`) between stitched segments to prevent audible clicks/pops.
- Generate the interactive local review deck (`review.html`) with raw vs. cleaned audio A/B playback and clickable keep/cut checkboxes:
  ```bash
  python3 "<skill-dir>/scripts/build-review-deck.py" "<workdir>" "<source>"
  ```
- Print the exact path to `sample.mp4` and `review.html` (plus `xdg-open` on Linux or `open` on macOS) and ask the user to confirm audio quality and transition smoothness.

### Phase 4: Final Render & Delivery (On User Approval)

Once the user approves `sample.mp4` and `cuts.tsv` (e.g., "looks good" / "this is good"):
1. Choose a descriptive `kebab-case` filename based on the talk content (or use the user's requested name, e.g., `talk-cleanup-skill-review.mp4`) and save the final `.mp4` and `.srt` in the parent output directory next to the source recording (outside `<stem>-work/`).
2. Render `<output-dir>/<descriptive-name>.mp4` from all approved `keep` rows in `cuts.tsv` with `+faststart` (`-movflags +faststart`).
3. Re-run Whisper on the final rendered audio to produce `<output-dir>/<descriptive-name>.srt` so captions stay locked to the edited timeline.
4. Explicitly output the exact absolute paths of the approved `<descriptive-name>.mp4` and `<descriptive-name>.srt` files (plus a ready-to-run `xdg-open "<path>"` command on Linux or `open "<path>"` on macOS), along with original vs. final duration and file sizes.

---

## 4. Optional Short-Form Clip Rules (`short-clip`)

When asked to pull a highlight or vertical 9:16 clip from a longer recording:
- Identify a self-contained opening setup and natural ending.
- Hold useful frames instead of making constant cuts for motion; switch between speaker, split 50/50, and screen capture only when the visual information changes.
- Keep captions clear of faces and key code/UI regions. Generate styled word-highlight `.ass` captions from Whisper JSON via:
  ```bash
  python3 "<skill-dir>/scripts/json-to-ass.py" "<whisper-json>" "<workdir>/captions.ass" --width 1080 --height 1920 --margin-v 180
  ```
  Then burn in with `ffmpeg -vf "ass=<workdir>/captions.ass"`.
- Export for local review only; never upload or publish automatically.
