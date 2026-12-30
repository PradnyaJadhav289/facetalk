from copy import deepcopy

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import KeyboardSession


KEYBOARD_LAYOUT = (
    ("A", "B", "C", "D", "E", "F"),
    ("G", "H", "I", "J", "K", "L"),
    ("M", "N", "O", "P", "Q", "R"),
    ("S", "T", "U", "V", "W", "X"),
    ("Y", "Z")
)

SUPPORTED_ACTIONS = {
    "MOVE_LEFT",
    "MOVE_RIGHT",
    "MOVE_UP",
    "MOVE_DOWN",
    "SELECT",
    "SPACE",
    "BACKSPACE",
    "CLEAR"
}


def create_initial_keyboard_state():
    layout = [list(row) for row in KEYBOARD_LAYOUT]

    return {
        "layout": layout,
        "current_row": 0,
        "current_column": 0,
        "highlighted_character": layout[0][0],
        "selected_text": ""
    }


def _get_active_session(
    db: Session,
    user_id: int,
    session_id: int,
    lock: bool = False
):
    statement = select(KeyboardSession).where(
        KeyboardSession.id == session_id,
        KeyboardSession.user_id == user_id
    )

    if lock:
        statement = statement.with_for_update()

    session = db.scalar(statement)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Keyboard session not found"
        )

    if session.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Keyboard session is not active"
        )

    return session


def _normalized_state(session: KeyboardSession):
    state = deepcopy(session.keyboard_state)

    if not isinstance(state, dict):
        state = create_initial_keyboard_state()

    layout = state.get("layout")
    if not isinstance(layout, list) or not layout:
        state = create_initial_keyboard_state()
        layout = state["layout"]

    layout = [
        [str(character) for character in row]
        for row in layout
        if isinstance(row, list) and row
    ]

    if not layout:
        state = create_initial_keyboard_state()
        layout = state["layout"]

    try:
        row = int(state.get("current_row", 0))
        column = int(state.get("current_column", 0))
    except (TypeError, ValueError):
        row = 0
        column = 0

    row = min(max(row, 0), len(layout) - 1)
    column = min(max(column, 0), len(layout[row]) - 1)

    selected_text = state.get("selected_text", "")
    if not isinstance(selected_text, str):
        selected_text = ""

    state.update({
        "layout": layout,
        "current_row": row,
        "current_column": column,
        "highlighted_character": layout[row][column],
        "selected_text": selected_text
    })

    return state


def _state_response(session: KeyboardSession, state: dict):
    return {
        "session_id": session.id,
        "layout": state["layout"],
        "current_row": state["current_row"],
        "current_column": state["current_column"],
        "highlighted_character": state["highlighted_character"],
        "selected_text": state["selected_text"],
        "session_status": session.status
    }


def _load_or_initialize_state(db: Session, session: KeyboardSession):
    state = _normalized_state(session)

    if session.keyboard_state != state:
        session.keyboard_state = state
        db.add(session)
        db.commit()
        db.refresh(session)

    return state


def get_keyboard_layout(
    db: Session,
    user_id: int,
    session_id: int
):
    session = _get_active_session(
        db,
        user_id,
        session_id,
        lock=True
    )
    state = _load_or_initialize_state(db, session)

    return {
        "session_id": session.id,
        "layout": state["layout"]
    }


def get_keyboard_state(
    db: Session,
    user_id: int,
    session_id: int
):
    session = _get_active_session(
        db,
        user_id,
        session_id,
        lock=True
    )
    state = _load_or_initialize_state(db, session)

    return _state_response(session, state)


def get_sentence(
    db: Session,
    user_id: int,
    session_id: int
):
    session = _get_active_session(
        db,
        user_id,
        session_id,
        lock=True
    )
    state = _load_or_initialize_state(db, session)

    return {
        "session_id": session.id,
        "sentence": state["selected_text"]
    }


def process_keyboard_action(
    db: Session,
    user_id: int,
    session_id: int,
    action: str
):
    if action not in SUPPORTED_ACTIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported keyboard action"
        )

    session = _get_active_session(
        db,
        user_id,
        session_id,
        lock=True
    )
    state = _normalized_state(session)
    layout = state["layout"]
    row = state["current_row"]
    column = state["current_column"]

    if action == "MOVE_LEFT":
        column = max(0, column - 1)
    elif action == "MOVE_RIGHT":
        column = min(len(layout[row]) - 1, column + 1)
    elif action == "MOVE_UP":
        row = max(0, row - 1)
        column = min(column, len(layout[row]) - 1)
    elif action == "MOVE_DOWN":
        row = min(len(layout) - 1, row + 1)
        column = min(column, len(layout[row]) - 1)
    elif action == "SELECT":
        state["selected_text"] += layout[row][column]
    elif action == "SPACE":
        state["selected_text"] += " "
    elif action == "BACKSPACE":
        state["selected_text"] = state["selected_text"][:-1]
    elif action == "CLEAR":
        state["selected_text"] = ""

    state.update({
        "current_row": row,
        "current_column": column,
        "highlighted_character": layout[row][column]
    })

    session.keyboard_state = state

    try:
        db.add(session)
        db.commit()
        db.refresh(session)
    except Exception:
        db.rollback()
        raise

    return _state_response(session, state)
