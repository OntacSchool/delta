from __future__ import annotations

from typing import Optional


def planning_prompt(goal: str, max_steps: int, prior_context: Optional[str] = None) -> str:
    context_block = ""
    if prior_context:
        context_block = (
            "\nKnown context about this project from previous sessions:\n"
            f"{prior_context}\n"
        )
    return (
        "You are a planning agent. Decompose the following coding goal into at most "
        f"{max_steps} concrete, ordered steps a coding agent can execute.\n"
        f"{context_block}"
        f"\nGoal:\n{goal}\n\n"
        "Output ONLY a JSON array, no prose, no code fences. Each element must be an "
        'object with keys "title" (short), "detail" (one or two sentences describing '
        'exactly what to do), and "files_hint" (array of likely file paths, may be empty).'
    )


def step_prompt(goal: str, step_title: str, step_detail: str, prior_summaries: list[str]) -> str:
    history = ""
    if prior_summaries:
        joined = "\n".join(f"- {s}" for s in prior_summaries if s)
        history = f"\nProgress so far:\n{joined}\n"
    return (
        f"Overall goal: {goal}\n"
        f"{history}"
        f"\nCurrent step: {step_title}\n"
        f"{step_detail}\n\n"
        "Implement this step now by editing files in the current project directory. "
        "Keep changes focused on this step. When done, briefly summarize what you changed."
    )
