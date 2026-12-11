# Shared Agent Skills

Portable, vendor-neutral Agent Skills (`SKILL.md` + zero-dependency helper scripts) ready to drop into Gemini CLI / Antigravity (`~/.gemini/config/skills/`), Claude Code (`~/.claude/skills/`), Codex, or any tool supporting the Agent Skills format.

Every push to `main` automatically bundles each skill folder into a standalone `.zip` attached to the [latest release](https://github.com/kyleGrealis/shared-agent-skills/releases/latest).

---

## Skills Catalog

### 1. [`talk-cleanup`](skills/talk-cleanup/SKILL.md)

Local, subscription-free post-production cleanup for OBS conference talks, screen recordings, and technical demos on **Linux (x86_64)** and **macOS (Apple Silicon)**. Uses `deep-filter` (DeepFilterNet3) for noise suppression, `ffmpeg` for broadcast loudness normalization (`-16 LUFS`) and crossfaded cuts, OS-native Whisper (`whisper-ctranslate2` on Linux, `mlx_whisper` on macOS) for word-level timestamps, an interactive zero-dependency `review.html` A/B deck for human cut approval, and optional word-highlight `.ass` captions.

<p align="center">
  <img src="assets/talk-cleanup-review.jpg" alt="Interactive talk-cleanup review.html deck showing edited preview, cleaned vs. raw audio A/B players, and source recording" width="760" />
</p>

- **Direct download:** [`talk-cleanup.zip`](https://github.com/kyleGrealis/shared-agent-skills/releases/latest/download/talk-cleanup.zip)
- **Quick install (Gemini / Antigravity):**
  ```bash
  mkdir -p ~/.gemini/config/skills
  curl -fsSL https://github.com/kyleGrealis/shared-agent-skills/releases/latest/download/talk-cleanup.zip -o /tmp/talk-cleanup.zip
  unzip -o /tmp/talk-cleanup.zip -d ~/.gemini/config/skills/
  ```
- **Quick install (Claude Code):**
  ```bash
  mkdir -p ~/.claude/skills
  curl -fsSL https://github.com/kyleGrealis/shared-agent-skills/releases/latest/download/talk-cleanup.zip -o /tmp/talk-cleanup.zip
  unzip -o /tmp/talk-cleanup.zip -d ~/.claude/skills/
  ```
- **Usage:** Invoke `/talk-cleanup <path-to-recording>` in your agent session. The built-in preflight checks for `ffmpeg`, `deep-filter`, and Whisper and walks you through one-time installation if anything is missing.

---

## Manual Install (All Skills)

```bash
git clone https://github.com/kyleGrealis/shared-agent-skills.git
cp -r shared-agent-skills/skills/* ~/.gemini/config/skills/
```

## License

MIT. See [LICENSE](LICENSE).
