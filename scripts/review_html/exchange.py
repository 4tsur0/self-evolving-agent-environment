"""Resume writer decisions across agent tool calls without repeating external requests."""

import json

from .history import digest, require


def fingerprint(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


class Pending(Exception):
    """A question for the calling agent. No user decision has been requested."""

    def __init__(self, step, data, identifier, state):
        self.question = dict(step=step, data=data, id=identifier)
        self.state = state


class Exchange:
    def __init__(self, state=None, answer=None):
        self.state = state
        self.answer = answer
        self.index = 0

    def start(self, report, html, record):
        key = fingerprint([report, html, record])
        if not self.state:
            require(self.answer is None, "対応する書き手の確認がありません。")
            self.state = {"key": key, "events": []}
        require(self.state["key"] == key, "報告内容か契約記録が変わりました。確認をやり直してください。")

    def step(self, step, data, call=None):
        # Replay only the exact checked sequence. Cache model results as data,
        # never as instructions, so resuming a check cannot resend a prior prompt.
        events = self.state["events"]
        identifier = fingerprint([self.state["key"], self.index, step, data])
        if self.index < len(events):
            saved, value = events[self.index]
            require(saved == identifier, "書き手の確認記録が一致しません。")
        else:
            if call is not None:
                require(self.answer is None, "先に書き手の確認が必要です。")
                value = call()
            elif self.answer is None:
                raise Pending(step, data, identifier, self.state)
            else:
                require(self.answer.get("id") == identifier, "直前の確認に対応する回答が必要です。")
                value = self.answer["value"]
                self.answer = None
            events.append([identifier, value])
        self.index += 1
        return value
