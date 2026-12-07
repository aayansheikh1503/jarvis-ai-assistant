# J.A.R.V.I.S. — Voice AI Assistant

![tests](https://github.com/aayansheikh1503/jarvis-ai-assistant/actions/workflows/tests.yml/badge.svg)

A personal AI assistant you can **talk to**. It listens (Whisper speech-to-text),
thinks with an LLM that **calls tools** (web search, Wikipedia, weather, apps, notes,
reminders, maths), **remembers you** between sessions, and **answers out loud**
with a neural voice. It runs in the terminal with your microphone, or in the browser.

<!-- Add after deploying: **Live demo:** https://<your-app>.streamlit.app -->

## What it can do

| Ask | What happens |
|---|---|
| "What's the weather in Bengaluru tomorrow?" | `weather` → Open-Meteo forecast |
| "Who won the last cricket World Cup?" | `web_search` → DuckDuckGo results, summarised |
| "Tell me about Alan Turing" | `wikipedia` summary |
| "Open VS Code and play lofi on YouTube" | `open_app` + `play_on_youtube` (two tools in one turn) |
| "Remind me to stretch in 20 minutes" | `set_reminder` → spoken alert later |
| "Note: revise graphs before Friday" / "What are my notes?" | `add_note` / `list_notes` (saved to disk) |
| "What's 18% GST on 2,499?" | `calculate` (safe AST evaluator, no `eval`) |
| "I'm preparing for SDE internships" | `remember` → used in every future conversation |
| "How's my battery?" | `system_status` (CPU, RAM, disk, battery) |

## Architecture

```
 🎙 mic ─► Whisper STT ─┐
                         ▼
  ⌨ text ───────► Jarvis brain (jarvis/assistant.py)
                   • system prompt + long-term memory + last 10 turns
                   • LLM tool-calling loop (max 6 steps)
                         │  tool calls          ▲ results
                         ▼                      │
                   Tool registry (jarvis/tools/)
                   info · productivity · system · memory
                         │
                         ▼
                   reply ─► Edge neural TTS / pyttsx3 ─► 🔊
```

- **Tool registry.** A `@tool` decorator turns a Python function into an LLM tool,
  and builds the JSON schema from its type hints. Adding a skill is one function.
- **Safety by design.** Apps launch only from an allow-list, the calculator walks the
  AST instead of calling `eval`, websites must be http(s), and tool errors go back to
  the LLM instead of crashing.
- **Provider-agnostic.** It uses the OpenAI-compatible API, so it runs on Groq's free tier by default
  (LLM plus Whisper), or on OpenAI or a local Ollama model.
- **Memory.** Facts the user shares are stored in `~/.jarvis/memory.json` and added to
  the system prompt.

## Run it

```bash
git clone https://github.com/aayansheikh1503/jarvis-ai-assistant.git
cd jarvis-ai-assistant
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-voice.txt

export LLM_API_KEY=gsk_...      # free: https://console.groq.com/keys  (Windows: set LLM_API_KEY=...)
export JARVIS_USER=Aayan

python main.py --voice          # push-to-talk with your microphone, spoken replies
python main.py                  # type, spoken replies
streamlit run app.py            # browser UI with mic recording
```

For a public web deployment, set `JARVIS_WEB_DEMO=1` and `JARVIS_TZ=Asia/Kolkata`. Jarvis then keeps
only the information tools, and gives each visitor their own private memory.

Settings (env vars): `LLM_MODEL` (default `llama-3.3-70b-versatile`), `LLM_BASE_URL`,
`STT_MODEL` (default `whisper-large-v3-turbo`), `TTS_VOICE` (default `en-IN-PrabhatNeural`).

## Tests

```bash
pip install -r requirements-dev.txt && pytest -q
```

There are 21 tests. They cover the tool-calling loop with a scripted fake LLM (multi-step calls, unknown
tools, malformed arguments, step limit), memory in the prompt, schema generation, the
calculator's refusal of code injection, the app allow-list, notes, reminders and memory persistence.

## Project structure

```
jarvis/assistant.py       LLM brain and tool loop
jarvis/memory.py          long-term memory + remember/forget tools
jarvis/voice.py           speech-to-text, text-to-speech, mic recording
jarvis/tools/registry.py  @tool decorator → JSON schema
jarvis/tools/info.py      web search, Wikipedia, weather, time
jarvis/tools/productivity.py  notes, reminders, calculator
jarvis/tools/system.py    open apps/sites, YouTube, system status
main.py                   terminal app
app.py                    Streamlit web app
```

## Roadmap

- Wake word ("Hey Jarvis") with openWakeWord
- Streaming replies so speech starts sooner
- Calendar and email tools through Google APIs
- Retrieval over personal documents (see my [semantic-search-engine](https://github.com/aayansheikh1503/semantic-search-engine))
