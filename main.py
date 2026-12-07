"""Run Jarvis in the terminal.

    python main.py            # type to chat, replies are spoken
    python main.py --voice    # push-to-talk with the microphone
    python main.py --mute     # text only
"""
import argparse
import os
import sys

from jarvis import config, voice
from jarvis.assistant import Jarvis
from jarvis.tools import productivity


def main() -> None:
    p = argparse.ArgumentParser(description="Jarvis AI assistant")
    p.add_argument("--voice", action="store_true", help="speak to Jarvis with the microphone")
    p.add_argument("--mute", action="store_true", help="don't speak replies")
    args = p.parse_args()

    if not os.getenv("LLM_API_KEY"):
        sys.exit("Set LLM_API_KEY first (free key: https://console.groq.com/keys)")

    jarvis = Jarvis()
    say = (lambda t: None) if args.mute else voice.speak_local
    productivity.REMINDER_CALLBACK = lambda m: (print(f"\n⏰ {m}"), say(m))

    greeting = f"Hello {config.USER_NAME}. Jarvis online. How can I help?"
    print(f"🤖 {greeting}\n(type 'exit' to quit, 'reset' to clear the conversation)")
    say(greeting)

    while True:
        try:
            if args.voice:
                input("\nPress Enter to talk...")
                text = voice.transcribe(jarvis.llm, voice.record_until_enter())
                print(f"🧑 {text}")
            else:
                text = input("\n🧑 ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text.lower() in {"exit", "quit", "bye"}:
            say("Goodbye.")
            break
        if text.lower() == "reset":
            jarvis.reset()
            print("Conversation cleared.")
            continue
        reply = jarvis.ask(text)
        for c in reply.tool_calls:
            print(f"   ⚙ {c.name}({c.arguments})")
        print(f"🤖 {reply.text}")
        say(reply.text)


if __name__ == "__main__":
    main()
