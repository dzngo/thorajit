"""Scoring and statistics for two-player games."""

from __future__ import annotations


JUDGMENTS = {'even_better': ('Even better!', 3), 'exactly': ('Exactly!', 2),
             'almost': ('Almost!', 1), 'not_quite': ('Not quite', 0)}


def judge_answer(state: dict, storyteller_id: str, listener_id: str, judgment: str) -> None:
    """Record one judgment exactly once, then check the target."""
    if state.get("round_summary"):
        return
    if judgment not in JUDGMENTS:
        raise ValueError("Choose a valid judgment.")
    submissions = state.get("answer_submissions") or {}
    if (
        storyteller_id == listener_id
        or not str(submissions.get(storyteller_id) or "").strip()
        or not str(submissions.get(listener_id) or "").strip()
    ):
        raise ValueError("Both players must submit answers before judgment.")
    level = state.get("selected_level")
    if level not in ("shallow", "deep"):
        raise ValueError("A valid question level is required.")
    points = JUDGMENTS[judgment][1] * (2 if level == "deep" else 1)
    correct = points > 0
    scores = state.setdefault("scores", {})
    scores[listener_id] = scores.get(listener_id, 0) + points
    record = {
        "round": state.get("round", 1),
        "storyteller_id": storyteller_id,
        "listener_id": listener_id,
        "level": level,
        "correct": correct,
        "judgment": judgment,
        "points": points,
        "theme": state.get("selected_theme"),
        "question": (state.get("question") or {}).get("question", ""),
        "answers": dict(submissions),
    }
    completed = state.setdefault("completed_rounds", [])
    completed.append(record)
    winners = []
    if scores and max(scores.values()) >= state["max_score"]:
        high = max(scores.values())
        winners = [pid for pid, score in scores.items() if score == high]
    state["round_summary"] = {"correct": correct, "judgment": judgment, "listener_id": listener_id, "points": points, "winners": winners}
    state["phase"] = "reveal"


def player_statistics(state: dict, player_id: str) -> dict:
    rounds = [round_ for round_ in state.get("completed_rounds", []) if round_.get("listener_id") == player_id]
    correct = [round_ for round_ in rounds if round_.get("correct")]
    return {
        "turns": len(rounds),
        "correct": len(correct),
        "accuracy": len(correct) / len(rounds) if rounds else None,
        "shallow": sum(round_.get("level") == "shallow" for round_ in correct),
        "deep": sum(round_.get("level") == "deep" for round_ in correct),
    }
