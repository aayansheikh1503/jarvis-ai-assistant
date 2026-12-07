"""Jarvis web UI: chat or talk through the browser microphone, hear spoken replies."""
import os

import streamlit as st

st.set_page_config(page_title="J.A.R.V.I.S.", page_icon="🤖", layout="centered")

for key in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "JARVIS_USER", "JARVIS_TZ", "JARVIS_WEB_DEMO"):
    if key not in os.environ:
        try:
            if key in st.secrets:
                os.environ[key] = st.secrets[key]
        except FileNotFoundError:
            pass

import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

from jarvis import voice  # noqa: E402
from jarvis.assistant import Jarvis  # noqa: E402
from jarvis.memory import Memory  # noqa: E402
from jarvis.tools import REGISTRY  # noqa: E402

# On a public server, tools that act on "this computer" or keep shared files make no sense,
# so the hosted demo keeps only information tools and gives each visitor a private memory.
WEB_DEMO = os.getenv("JARVIS_WEB_DEMO", "").lower() in {"1", "true", "yes"}
WEB_SAFE = {"get_time", "web_search", "wikipedia", "weather", "calculate", "remember", "forget"}

st.title("🤖 J.A.R.V.I.S.")
st.caption("Voice AI assistant: web search, Wikipedia, weather, notes, reminders, maths and long-term memory.")
if os.getenv("JARVIS_WEB_DEMO", "").lower() in {"1", "true", "yes"}:
    st.info("Web demo: computer-control tools (open apps, reminders, notes) work when you run Jarvis locally.", icon="ℹ️")

if not os.getenv("LLM_API_KEY"):
    st.error("Set LLM_API_KEY (free Groq key) as an environment variable or in Streamlit secrets.")
    st.stop()

if "jarvis" not in st.session_state:
    if WEB_DEMO:
        tools = {k: v for k, v in REGISTRY.items() if k in WEB_SAFE}
        memory = Memory(Path(tempfile.mkdtemp(prefix="jarvis-")) / "memory.json")
        st.session_state.jarvis = Jarvis(tools=tools, memory=memory)
    else:
        st.session_state.jarvis = Jarvis()
    st.session_state.log = []
jarvis = st.session_state.jarvis

with st.sidebar:
    speak = st.toggle("Speak replies", value=True)
    if st.button("New conversation"):
        jarvis.reset()
        st.session_state.log = []
    st.markdown("**Remembered about you**")
    for f in jarvis.memory.facts() or ["Nothing yet. Tell me about yourself!"]:
        st.markdown(f"- {f}")

for role, text in st.session_state.log:
    st.chat_message(role).markdown(text)

audio = st.audio_input("Talk to Jarvis")
typed = st.chat_input("...or type here")

text = typed
if audio is not None and st.session_state.get("last_audio") != audio.file_id:
    st.session_state.last_audio = audio.file_id
    with st.spinner("Transcribing..."):
        text = voice.transcribe(jarvis.llm, audio.getvalue(), "speech.wav")

if text:
    st.chat_message("user").markdown(text)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            reply = jarvis.ask(text)
        for c in reply.tool_calls:
            st.caption(f"⚙ used `{c.name}`")
        st.markdown(reply.text)
        if speak and reply.text:
            try:
                st.audio(voice.synthesize(reply.text), format="audio/mp3", autoplay=True)
            except Exception as e:
                st.caption(f"(voice unavailable: {e})")
    st.session_state.log += [("user", text), ("assistant", reply.text)]
