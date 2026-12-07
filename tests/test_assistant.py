from types import SimpleNamespace as NS

from jarvis.assistant import Jarvis
from jarvis.memory import Memory


def msg(content=None, calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=calls))])


def call(name, args, id="c1"):
    return NS(id=id, function=NS(name=name, arguments=args))


class ScriptedLLM:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, **kw):
        self.requests.append(kw)
        return self.responses.pop(0)


def test_tool_loop_runs_tool_and_answers(tmp_path):
    llm = ScriptedLLM(msg(calls=[call("calculate", '{"expression": "12*12"}')]), msg("That's 144."))
    j = Jarvis(llm=llm, model="m", memory=Memory(tmp_path / "m.json"))
    reply = j.ask("what is 12 times 12")
    assert reply.text == "That's 144."
    assert '"result": 144' in reply.tool_calls[0].result
    tool_msg = llm.requests[1]["messages"][-1]
    assert tool_msg["role"] == "tool" and tool_msg["tool_call_id"] == "c1"


def test_unknown_tool_and_bad_args_do_not_crash(tmp_path):
    llm = ScriptedLLM(
        msg(calls=[call("hack_nasa", "{}", "a"), call("calculate", "{oops", "b")]),
        msg("I couldn't do that."),
    )
    reply = Jarvis(llm=llm, model="m", memory=Memory(tmp_path / "m.json")).ask("hi")
    assert "unknown tool" in reply.tool_calls[0].result
    assert "error" in reply.tool_calls[1].result
    assert reply.text == "I couldn't do that."


def test_memory_goes_into_system_prompt_and_history_is_kept(tmp_path):
    mem = Memory(tmp_path / "m.json")
    mem.add("User is a B.Tech AIML student")
    llm = ScriptedLLM(msg("Hi!"), msg("Sure."))
    j = Jarvis(llm=llm, model="m", memory=mem)
    j.ask("hello")
    j.ask("and again")
    system = llm.requests[1]["messages"][0]["content"]
    assert "B.Tech AIML student" in system
    assert [m["content"] for m in llm.requests[1]["messages"][1:]] == ["hello", "Hi!", "and again"]
    j.reset()
    assert j.history == []


def test_step_limit(tmp_path):
    llm = ScriptedLLM(*[msg(calls=[call("get_time", "{}")]) for _ in range(6)])
    reply = Jarvis(llm=llm, model="m", memory=Memory(tmp_path / "m.json")).ask("loop")
    assert "too many steps" in reply.text and len(reply.tool_calls) == 6


def test_each_jarvis_has_its_own_memory(tmp_path):
    a_mem, b_mem = Memory(tmp_path / "a.json"), Memory(tmp_path / "b.json")
    llm = ScriptedLLM(msg(calls=[call("remember", '{"fact": "likes chess"}')]), msg("Noted."))
    Jarvis(llm=llm, model="m", memory=a_mem).ask("I like chess")
    Jarvis(llm=ScriptedLLM(), model="m", memory=b_mem)
    assert a_mem.facts() == ["likes chess"] and b_mem.facts() == []
