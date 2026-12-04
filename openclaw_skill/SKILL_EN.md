---
name: class-analizer
description: Records virtual classes (Google Meet, Zoom, Teams) and automatically generates study guides in Markdown, PDF, and audio narration (TTS) using Google Gemini, Anthropic Claude, OpenAI, or DeepSeek.
---

# ClassAnalizer Skill for OpenClaw

**[Español](SKILL.md)** | **English**

This skill enables the OpenClaw agent to control class recordings and generate multi-format academic study summaries.

Set the default provider with `AI_PROVIDER` (`gemini`, `anthropic`, `openai`, or `deepseek`) in `.env`. Claude, OpenAI, and DeepSeek use local transcription with `faster-whisper`, which downloads the Whisper model on the first run.

## Supported Commands and Triggers:

1. **Start Recording:**
   - User prompt: *"Record my [Subject] class"* or *"Start recording Distributed Systems"*.
   - Execution: `uv run python openclaw_skill/bridge.py --action start --subject "[Subject]" --json`

2. **Check Status:**
   - User prompt: *"Is the class recording?"* or *"How long have we been recording?"*.
   - Execution: `uv run python openclaw_skill/bridge.py --action status --json`

3. **Stop and Process Study Guide:**
   - User prompt: *"Class is over"*, *"Stop recording and generate the study guide"*.
   - Execution: `uv run python openclaw_skill/bridge.py --action stop --json`
   - The agent receives the paths to the generated Markdown file, PDF document, and TTS audio narration, and can deliver the summary directly to the user via Telegram/WhatsApp/Discord.

To specify a provider, model, or output language on demand, append `--provider deepseek`, `--model deepseek-v4-flash`, or `--language en` / `--language es` / `--language auto` to the `stop` command.
