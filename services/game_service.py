"""Game lifecycle helpers and data management."""

from __future__ import annotations

import copy
import random
import uuid
from typing import Any, Dict, List

from models import (
    Player,
    PlayerRole,
    Room,
)
from services.room_service import RoomService
from services.migration_drain import ensure_new_games_allowed


def _player_scores(players: List[Player]) -> Dict[str, int]:
    return {player.player_id: 0 for player in players}


class GameStateConflictError(Exception):
    """The game changed since this player loaded their current view."""


class LeaveWouldEndGame(Exception):
    """A fresh confirmation is needed because leaving would end the game."""


class GameService:
    """Keeps track of game state stored with the room."""

    def __init__(self, room_service: RoomService) -> None:
        self.room_service = room_service

    @staticmethod
    def leaving_ends_game(room: Room) -> bool:
        remaining = len(room.players) - 1
        if (room.game_state or {}).get("game_style") == "hot_seat":
            return remaining < 4
        return remaining < 2 or ((room.game_state or {}).get("game_mode") == "standard" and remaining == 2)

    def leave_game(self, room: Room, player_id: str, *, confirm_end: bool = False) -> Room:
        """Remove a player and reconcile the current turn atomically."""
        def leave(latest: Room) -> None:
            state = latest.game_state or {}
            player = next((p for p in latest.players if p.player_id == player_id), None)
            if not latest.started or not player:
                raise GameStateConflictError("The game or player has changed. Please refresh.")
            ends_game = self.leaving_ends_game(latest)
            if ends_game and not confirm_end:
                raise LeaveWouldEndGame("Leaving now will end the game for everyone.")
            if state.get("phase") == "reveal" and not state.get("round_summary"):
                raise GameStateConflictError("The round results are still being prepared. Please try again.")
            order = list(state.get("storyteller_order") or [])
            index = state.get("turn_index", 0) % len(order) if order else 0
            storyteller = order[index] if order else None
            latest.players = [p for p in latest.players if p.player_id != player_id]
            if latest.host_id == player_id and latest.players:
                new_host = min(latest.players, key=lambda p: p.joined_at)
                new_host.role = PlayerRole.HOST
                latest.host_id, latest.host_name = new_host.player_id, new_host.name
            state.setdefault("pending_reveals", {}).pop(player_id, None)
            state.setdefault("pending_hot_seat_rejections", {}).pop(player_id, None)
            state.setdefault("departed_players", {})[player_id] = player.to_dict()
            state["reveal_ready"] = [pid for pid in state.get("reveal_ready", []) if pid != player_id]
            state.setdefault("saved_questions_by_player", {}).pop(player_id, None)
            state.setdefault("answer_drafts", {}).pop(player_id, None)
            if ends_game:
                state["phase"] = "results"
                state["pending_reveals"] = {}
                if state.get("game_style") == "hot_seat" and latest.players:
                    active_scores = {p.player_id: (state.get("scores") or {}).get(p.player_id, 0) for p in latest.players}
                    high = max(active_scores.values())
                    state["winners"] = [pid for pid, score in active_scores.items() if score == high]
                    state["no_winner"] = False
                else:
                    state["winners"] = []
                    state["no_winner"] = True
                reason = ("fewer than four players remain in Hot Seat" if state.get("game_style") == "hot_seat"
                          else "fewer than two players remain" if len(latest.players) < 2
                          else "only two players remain in a standard game")
                state["end_reason"] = f"{player.name} left, so the game ended because {reason}."
            elif storyteller == player_id and state.get("phase") not in {"reveal", "results"}:
                next_id = next((order[(index + offset) % len(order)] for offset in range(1, len(order))
                                if order[(index + offset) % len(order)] != player_id), None)
                state["storyteller_order"] = [pid for pid in order if pid != player_id]
                state["turn_index"] = state["storyteller_order"].index(next_id) if next_id else 0
                self._prepare_next_turn_state(state, False)
            elif state.get("phase") != "reveal":
                state["storyteller_order"] = [pid for pid in order if pid != player_id]
                if storyteller in state["storyteller_order"]:
                    state["turn_index"] = state["storyteller_order"].index(storyteller)
                elif state["storyteller_order"]:
                    state["turn_index"] = index % len(state["storyteller_order"])
                if state.get("phase") == "hot_seat_voting":
                    state.setdefault("hot_seat_votes", {}).pop(player_id, None)
                    self._finish_hot_seat_vote(state, [p.player_id for p in latest.players if p.player_id != storyteller])
                elif state.get("phase") == "answer_entry":
                    submissions = state.get("answer_submissions") or {}
                    submissions.pop(player_id, None)
                    state["answer_submissions"] = submissions
                    if all(p.player_id in submissions for p in latest.players):
                        options = [{'label': '', 'text': submissions[p.player_id].strip(),
                                    'kind': 'true' if p.player_id == storyteller else 'listener',
                                    'owner_id': p.player_id} for p in latest.players]
                        random.shuffle(options)
                        for idx, option in enumerate(options):
                            option['label'] = chr(ord('A') + idx)
                        state['multiple_choice'] = {'options': options}
                        state['listener_guesses'] = {}
                        state['phase'] = 'guessing'
                elif state.get("phase") == "guessing":
                    options = (state.get("multiple_choice") or {}).get("options", [])
                    removed = {o.get("label") for o in options if o.get("owner_id") == player_id}
                    state["multiple_choice"]["options"] = [o for o in options if o.get("owner_id") != player_id]
                    invalidated = [pid for pid, guess in (state.get("listener_guesses") or {}).items()
                                   if pid != player_id and guess.get("label") in removed]
                    state["invalidated_guesses"] = list(set(state.get("invalidated_guesses") or []) | set(invalidated))
                    state["listener_guesses"] = {pid: guess for pid, guess in (state.get("listener_guesses") or {}).items()
                                                  if pid != player_id and guess.get("label") not in removed}
            state["last_departure"] = {"id": str(uuid.uuid4()), "name": player.name,
                                       "ended": ends_game, "new_host": latest.host_name if latest.host_id != player_id and player.role == PlayerRole.HOST else None}
            latest.game_state = state
            latest.update_timestamp()

        try:
            latest, _ = self.room_service.repository.update(room.room_code, leave)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def start_game(self, room: Room) -> Room:
        def start(latest: Room) -> None:
            ensure_new_games_allowed()
            if latest.started:
                raise ValueError("This game has already started.")
            if len(latest.players) < 2:
                raise ValueError("At least two players are required to start the game.")
            if latest.settings.game_style == "hot_seat" and len(latest.players) < 4:
                raise ValueError("Hot Seat requires at least four players.")
            if not latest.settings.max_score_customized:
                latest.settings.max_score = 10 if len(latest.players) == 2 else 100
            order = [player.player_id for player in latest.players]
            random.shuffle(order)
            pending_reveals = copy.deepcopy((latest.game_state or {}).get("pending_reveals") or {})
            latest.started = True
            latest.game_state = self._build_initial_state(latest, order)
            if pending_reveals:
                latest.game_state["pending_reveals"] = pending_reveals
            latest.update_timestamp()

        try:
            latest, _ = self.room_service.repository.update(room.room_code, start)
        except KeyError as exc:
            raise ValueError("This room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def set_state(self, room: Room, state: Dict[str, Any]) -> Room:
        expected = copy.deepcopy(room.game_state)

        def apply(latest: Room) -> None:
            if not latest.started or latest.game_state != expected:
                raise GameStateConflictError("The game changed while you were making that choice.")
            previous = latest.game_state
            if (previous.get("game_style") == "hot_seat"
                    and previous.get("phase") not in ("theme_selection", "level_selection", "saved_questions")
                    and previous.get("selected_theme") is not None and previous.get("selected_level") is not None
                    and state.get("round") == previous.get("round")
                    and (state.get("selected_theme") != previous.get("selected_theme")
                         or state.get("selected_level") != previous.get("selected_level")
                         or state.get("phase") in ("theme_selection", "level_selection"))):
                raise GameStateConflictError("The Hot Seat theme and level are locked for this turn.")
            latest.game_state = copy.deepcopy(state)
            latest.update_timestamp()

        try:
            latest, _ = self.room_service.repository.update(room.room_code, apply)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    @staticmethod
    def _hot_seat_event(state: dict, action: str) -> None:
        question_id = (state.get("question") or {}).get("question_id")
        if question_id:
            state.setdefault("question_events_pending", []).append(
                {"id": str(uuid.uuid4()), "question_id": question_id, "action": action})

    @classmethod
    def _finish_hot_seat_vote(cls, state: dict, listeners: list[str]) -> None:
        votes = state.get("hot_seat_votes") or {}
        if not listeners or not all(pid in votes for pid in listeners):
            return
        takes = sum(votes[pid] == "take" for pid in listeners)
        approved = takes > len(listeners) / 2
        state["phase"] = "answer_entry" if approved else "hot_seat_rejected"
        cls._hot_seat_event(state, "hot_seat_approved" if approved else "hot_seat_rejected")
        for pid in listeners:
            cls._hot_seat_event(state, "hot_seat_vote_" + votes[pid])
        if approved:
            cls._hot_seat_event(state, "hot_seat_played")
            question_id = (state.get("question") or {}).get("question_id")
            if question_id and question_id not in state.setdefault("confirmed_question_ids", []):
                state["confirmed_question_ids"].append(question_id)

    def cast_hot_seat_vote(self, room: Room, player_id: str, choice: str, vote_id: str) -> Room:
        if choice not in ("take", "pass"):
            raise ValueError("Choose Take or Pass.")
        def cast(latest: Room) -> None:
            state = latest.game_state
            if not latest.started or state.get("phase") != "hot_seat_voting" or state.get("hot_seat_vote_id") != vote_id:
                raise ValueError("This vote has ended.")
            order = state.get("storyteller_order") or []
            storyteller = order[state.get("turn_index", 0) % len(order)] if order else None
            listeners = [p.player_id for p in latest.players if p.player_id != storyteller]
            if player_id not in listeners or player_id in state.setdefault("hot_seat_votes", {}):
                raise ValueError("You cannot vote again.")
            state["hot_seat_votes"][player_id] = choice
            self._finish_hot_seat_vote(state, listeners)
            latest.update_timestamp()
        try:
            latest, _ = self.room_service.repository.update(room.room_code, cast)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def advance_rejected_hot_seat(self, room: Room, player_id: str, vote_id: str) -> Room:
        """Advance one player's view, preparing the next question only once."""
        def advance(latest: Room) -> None:
            state = latest.game_state
            if (not latest.started or state.get("game_style") != "hot_seat"
                    or not any(p.player_id == player_id for p in latest.players)):
                raise GameStateConflictError("This question has already moved on.")
            pending = state.setdefault("pending_hot_seat_rejections", {})
            held = pending.get(player_id) or []
            if held and held[0].get("hot_seat_vote_id") == vote_id:
                held.pop(0)
                if not held:
                    pending.pop(player_id, None)
                latest.update_timestamp()
                return
            if (held or state.get("phase") != "hot_seat_rejected"
                    or state.get("hot_seat_vote_id") != vote_id):
                raise GameStateConflictError("This question has already moved on.")
            fields = ("round", "turn_index", "storyteller_order", "game_mode", "game_style", "question",
                      "selected_theme", "selected_level", "scores", "max_score", "hot_seat_vote_id")
            snapshot = {key: copy.deepcopy(state[key]) for key in fields if key in state}
            snapshot["phase"] = "hot_seat_rejected"
            for player in latest.players:
                if player.player_id != player_id:
                    pending.setdefault(player.player_id, []).append(copy.deepcopy(snapshot))
            state["question"] = None
            state["question_autogen_attempted"] = False
            state["hot_seat_generation_owner"] = player_id
            state["phase"] = "question_generation"
            latest.update_timestamp()
        try:
            latest, _ = self.room_service.repository.update(room.room_code, advance)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def claim_hot_seat_generation(self, room: Room, player_id: str) -> Room:
        """Allow another player to recover a generation interrupted by disconnect."""
        def claim(latest: Room) -> None:
            state = latest.game_state
            if (not latest.started or state.get("game_style") != "hot_seat"
                    or state.get("phase") != "question_generation" or state.get("question")
                    or not any(p.player_id == player_id for p in latest.players)):
                raise GameStateConflictError("This question has already moved on.")
            state["hot_seat_generation_owner"] = player_id
            state["question_autogen_attempted"] = False
            latest.update_timestamp()
        try:
            latest, _ = self.room_service.repository.update(room.room_code, claim)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def skip_hot_seat_round(self, room: Room, player_id: str, vote_id: str) -> Room:
        def skip(latest: Room) -> None:
            state = latest.game_state
            order = state.get("storyteller_order") or []
            storyteller = order[state.get("turn_index", 0) % len(order)] if order else None
            if (not latest.started or state.get("game_style") != "hot_seat"
                    or state.get("phase") not in ("answer_entry", "hot_seat_approved")
                    or state.get("hot_seat_vote_id") != vote_id or player_id != storyteller):
                raise ValueError("This round can no longer be skipped.")
            scores = state.setdefault("scores", {})
            deltas = {p.player_id: (0 if p.player_id == storyteller else 1) for p in latest.players}
            for pid, points in deltas.items():
                scores[pid] = scores.get(pid, 0) + points
            high = max((scores.get(p.player_id, 0) for p in latest.players), default=0)
            winners = [p.player_id for p in latest.players if scores.get(p.player_id, 0) == high] if high >= state["max_score"] else []
            state["round_summary"] = {"hot_seat_skipped": True, "deltas": deltas, "guesses": {}, "winners": winners}
            state.setdefault("completed_rounds", []).append({
                "round": state.get("round", 1), "storyteller_id": storyteller,
                "theme": state.get("selected_theme"), "level": state.get("selected_level"),
                "question": (state.get("question") or {}).get("question", ""),
                "listener_ids": [p.player_id for p in latest.players if p.player_id != storyteller],
                "hot_seat_skipped": True, "guesses": {}, "options": [], "deltas": dict(deltas),
            })
            state["phase"] = "reveal"
            self._hot_seat_event(state, "hot_seat_storyteller_skipped")
            latest.update_timestamp()
        try:
            latest, _ = self.room_service.repository.update(room.room_code, skip)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def play_hot_seat_question(self, room: Room, player_id: str, vote_id: str) -> Room:
        def play(latest: Room) -> None:
            state = latest.game_state
            order = state.get("storyteller_order") or []
            storyteller = order[state.get("turn_index", 0) % len(order)] if order else None
            if (not latest.started or state.get("phase") != "hot_seat_approved"
                    or state.get("hot_seat_vote_id") != vote_id or player_id != storyteller):
                raise ValueError("This question is no longer available.")
            state["phase"] = "answer_entry"
            self._hot_seat_event(state, "hot_seat_played")
            latest.update_timestamp()
        try:
            latest, _ = self.room_service.repository.update(room.room_code, play)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def end_game(self, room: Room) -> Room:
        expected = copy.deepcopy(room.game_state)

        def end(latest: Room) -> None:
            if not latest.started or latest.game_state != expected:
                raise GameStateConflictError("The game changed before the lobby was reopened.")
            if (latest.game_state or {}).get("question_events_pending"):
                raise RuntimeError("Question statistics are still pending; retry before leaving the game.")
            pending_reveals = copy.deepcopy((latest.game_state or {}).get("pending_reveals") or {})
            latest.started = False
            latest.game_state = {"pending_reveals": pending_reveals} if pending_reveals else {}
            latest.update_timestamp()

        try:
            latest, _ = self.room_service.repository.update(room.room_code, end)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    def _build_initial_state(self, room: Room, order: List[str]) -> Dict[str, Any]:
        state: Dict[str, Any] = {
            "round": 1,
            "turn_index": 0,
            "storyteller_order": order,
            "phase": "theme_selection",
            "game_mode": "two_player" if len(room.players) == 2 else "standard",
            "game_style": room.settings.game_style,
            "selected_theme": None,
            "selected_level": None,
            "question": None,
            "question_autogen_attempted": False,
            "question_candidates": [],
            "question_candidate_pools": {},
            "current_candidate_index": 0,
            "question_history": {},
            "angle_history": {},
            "question_seen_by_player": {},
            "question_preference_history": {},
            "consecutive_question_skips": 0,
            "assisted_candidate_ids": [],
            "assisted_retry_after_skip": 5,
            "assisted_next_source": "ai",
            "confirmed_question_ids": [],
            "saved_questions_by_player": {},
            "question_events_pending": [],
            "answer_submissions": {},
            "answer_drafts": {},
            "multiple_choice": {"options": []},
            "listener_guesses": {},
            "scores": _player_scores(room.players),
            "max_score": room.settings.max_score,
            "round_summary": None,
            "completed_rounds": [],
            "winners": [],
        }
        return state

    def prepare_next_turn(self, room: Room, advance_round: bool = True) -> Room:
        state = copy.deepcopy(room.game_state or {})
        if not state:
            return room
        self._prepare_next_turn_state(state, advance_round)
        return self.set_state(room, state)

    def mark_reveal_ready(self, room: Room, player_id: str, reveal_state: Dict[str, Any] | None = None) -> Room:
        """Continue for one player; the host or Storyteller advances the shared game."""
        shown = reveal_state if reveal_state is not None else (room.game_state or {})
        expected_round = shown.get("round")
        expected_summary = copy.deepcopy(shown.get("round_summary"))

        def mark(latest: Room) -> None:
            state = latest.game_state or {}
            player_ids = {player.player_id for player in latest.players}
            if player_id not in player_ids:
                raise GameStateConflictError("Your player is no longer in this room.")
            pending = state.setdefault("pending_reveals", {})
            held = pending.get(player_id)
            if held and held.get("round") == expected_round and held.get("round_summary") == expected_summary:
                del pending[player_id]
                latest.update_timestamp()
                return
            if (not latest.started or state.get("phase") != "reveal" or state.get("round") != expected_round
                    or state.get("round_summary") != expected_summary):
                raise GameStateConflictError("The game has already moved on.")
            if not expected_summary:
                raise GameStateConflictError("The round results are still being prepared.")
            ready = set(state.get("reveal_ready") or []) & player_ids
            ready.add(player_id)
            state["reveal_ready"] = sorted(ready)
            order = state.get("storyteller_order") or []
            storyteller = order[state.get("turn_index", 0) % len(order)] if order else None
            if player_id in {latest.host_id, storyteller}:
                # Preserve a compact, immutable reveal for players who have not
                # continued yet, including those who have not loaded it at all.
                fields = ("round", "turn_index", "storyteller_order", "game_mode", "question",
                          "round_summary", "scores", "answer_submissions", "multiple_choice",
                          "selected_level", "selected_theme", "max_score")
                snapshot = {key: copy.deepcopy(state[key]) for key in fields if key in state}
                snapshot["phase"] = "reveal"
                for waiting_id in player_ids - ready:
                    pending.setdefault(waiting_id, copy.deepcopy(snapshot))
                winners = state["round_summary"].get("winners") or []
                if winners:
                    state["phase"] = "results"
                    state["winners"] = winners
                    if state.get("game_mode") == "two_player":
                        state["end_reason"] = f"Target score of {state['max_score']} reached."
                    else:
                        state["end_reason"] = (
                            "Game ended because at least one player reached the target score "
                            f"of {latest.settings.max_score}."
                        )
                else:
                    self._prepare_next_turn_state(state, True)
            latest.game_state = state
            latest.update_timestamp()

        try:
            latest, _ = self.room_service.repository.update(room.room_code, mark)
        except KeyError as exc:
            raise GameStateConflictError("The room is no longer available.") from exc
        room.__dict__.update(latest.__dict__)
        return room

    @staticmethod
    def _prepare_next_turn_state(state: Dict[str, Any], advance_round: bool) -> None:
        if advance_round:
            state["round"] = state.get("round", 1) + 1
            order = state.get("storyteller_order", [])
            if order:
                index = state.get("turn_index", 0) % len(order)
                departed = set(state.get("departed_players") or {})
                next_id = next((order[(index + offset) % len(order)] for offset in range(1, len(order) + 1)
                                if order[(index + offset) % len(order)] not in departed), None)
                order = [pid for pid in order if pid not in departed]
                state["storyteller_order"] = order
                state["turn_index"] = order.index(next_id) if next_id else 0
        else:
            state["turn_index"] = state.get("turn_index", 0)

        state["selected_theme"] = None
        state["selected_level"] = None
        state["question"] = None
        state["question_autogen_attempted"] = False
        state["consecutive_question_skips"] = 0
        state["assisted_candidate_ids"] = []
        state["assisted_retry_after_skip"] = 5
        state["assisted_next_source"] = "ai"
        state["question_candidates"] = []
        state["current_candidate_index"] = 0
        state["answer_submissions"] = {}
        state["answer_drafts"] = {}
        state["multiple_choice"] = {"options": []}
        state["listener_guesses"] = {}
        state["invalidated_guesses"] = []
        state["round_summary"] = None
        state.pop("hot_seat_votes", None)
        state.pop("hot_seat_vote_id", None)
        state.pop("hot_seat_generation_owner", None)
        state["reveal_ready"] = []
        order = state.get("storyteller_order") or []
        storyteller_id = order[state["turn_index"] % len(order)] if order else None
        saved = (state.get("saved_questions_by_player") or {}).get(storyteller_id, [])
        state["phase"] = "saved_questions" if saved and state.get("game_style") != "hot_seat" else "theme_selection"
