"""Why the arranger did what it did.

A decision is recorded where it is made, together with the reason it was made
for, so the plan sheet can say more than what came out. The reason is always
the rule that actually ran: a chord wins because it holds more of the bar's
melody, a section lifts because it is the second block. Nothing here is written
afterwards from the result.

The rules are the default source. When the optional local model is consulted
the decision says so, because a reader deciding whether to trust the
arrangement wants to know which half of it a model touched.
"""
from __future__ import annotations

from dataclasses import dataclass

NOTE = "note"
KINDS = ("key", "section", "driver", "chord", "style", "space",
         "strings", NOTE)


@dataclass(frozen=True)
class Decision:
    """One thing the arranger settled, and why."""

    kind: str
    where: str
    choice: str
    why: str
    source: str = "rules"

    def render(self) -> str:
        if self.kind == NOTE:
            return self.choice
        head = f"{self.where}: " if self.where else ""
        if not self.why:
            return f"{head}{self.choice}"
        return f"{head}{self.choice} because {self.why}"

    def row(self) -> tuple[str, str, str, str]:
        """Where, what, why, who, for the table in the plan sheet."""
        return (self.where, self.choice, self.why, self.source)


def section_label(section) -> str:
    """Where a section is, for the where column: "section B (bars 5-8)"."""
    return f"section {section.name} (bars {section.start_bar + 1}-{section.end_bar})"


def note(text: str) -> Decision:
    """A line of prose about the arrangement, not a decision of its own."""
    return Decision(kind=NOTE, where="", choice=text, why="")
