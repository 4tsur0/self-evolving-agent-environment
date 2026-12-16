"""One ordered decision for presentation only. This module cannot authorize actions."""

from __future__ import annotations

from dataclasses import dataclass

RULES = (
    "spec",          # new, revised, or a disposition even with an unchanged spec
    "beyond",        # irreversible and outside what the user authorized
    "different",
    "choice",
    "unexpected",
    "requested",
    "small",
)


@dataclass(frozen=True)
class Decision:
    rule: int | None
    local: bool

    @property
    def show(self) -> bool:
        return self.rule is None or self.rule <= 5


def decide(kind: str, signals: list[str]) -> Decision:
    if kind not in ("spec", "implementation") or not isinstance(signals, list):
        raise ValueError("報告の種類と判定材料を確認してください。")
    flags = set(signals)
    if flags.difference(RULES, {"irreversible", "uncertain"}):
        raise ValueError("未定義の判定材料です。")
    if kind == "spec":
        flags.add("spec")
    local = bool(flags & {"irreversible", "beyond"})
    for n, signal in enumerate(RULES, 1):
        if n > 5 and "uncertain" in flags:
            break
        if signal in flags:
            return Decision(n, local)
    return Decision(None, local)


def outcome(status: int, response: dict) -> str:
    """Do not infer approval from a comment, a transport event or an exit code."""
    decision = response.get("decision")
    if status == 0 and decision == "approved":
        return "承認"
    if decision in ("rejected", "annotated", "denied"):
        return "却下"
    return "未回答"
