from uuid import uuid4


def create_keyboard_session(client):
    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Virtual Keyboard Tester",
            "email": f"keyboard-{uuid4().hex}@example.com",
            "password": "TestPassword@123"
        }
    )

    assert registration.status_code == 201
    headers = {
        "Authorization": f"Bearer {registration.json()['access_token']}"
    }

    profile = client.post(
        "/profiles/",
        headers=headers,
        json={"profile_name": "Keyboard Profile"}
    )
    assert profile.status_code == 201

    profile_id = profile.json()["id"]
    activation = client.post(
        f"/profiles/{profile_id}/activate",
        headers=headers
    )
    assert activation.status_code == 200

    session = client.post(
        "/keyboard/start",
        headers=headers,
        json={"profile_id": profile_id}
    )
    assert session.status_code == 201

    return headers, session.json()["id"]


def send_action(client, headers, session_id, action):
    return client.post(
        f"/keyboard/{session_id}/actions",
        headers=headers,
        json={"action": action}
    )


def get_state(client, headers, session_id):
    response = client.get(
        f"/keyboard/{session_id}/state",
        headers=headers
    )
    assert response.status_code == 200
    return response.json()


def test_layout_and_initial_state(client):
    headers, session_id = create_keyboard_session(client)

    layout = client.get(
        f"/keyboard/{session_id}/layout",
        headers=headers
    )
    assert layout.status_code == 200
    assert layout.json()["layout"] == [
        ["A", "B", "C", "D", "E", "F"],
        ["G", "H", "I", "J", "K", "L"],
        ["M", "N", "O", "P", "Q", "R"],
        ["S", "T", "U", "V", "W", "X"],
        ["Y", "Z"]
    ]

    state = get_state(client, headers, session_id)
    assert state["current_row"] == 0
    assert state["current_column"] == 0
    assert state["highlighted_character"] == "A"
    assert state["selected_text"] == ""
    assert state["session_status"] == "active"


def test_navigation_in_all_directions_and_at_boundaries(client):
    headers, session_id = create_keyboard_session(client)

    assert send_action(
        client, headers, session_id, "MOVE_LEFT"
    ).json()["highlighted_character"] == "A"
    assert send_action(
        client, headers, session_id, "MOVE_UP"
    ).json()["highlighted_character"] == "A"

    right = send_action(client, headers, session_id, "MOVE_RIGHT")
    assert right.json()["highlighted_character"] == "B"

    down = send_action(client, headers, session_id, "MOVE_DOWN")
    assert down.json()["current_row"] == 1
    assert down.json()["current_column"] == 1
    assert down.json()["highlighted_character"] == "H"

    up = send_action(client, headers, session_id, "MOVE_UP")
    assert up.json()["highlighted_character"] == "B"

    state = get_state(client, headers, session_id)
    for _ in range(4):
        state = send_action(
            client, headers, session_id, "MOVE_DOWN"
        ).json()

    assert state["current_row"] == 4
    assert state["current_column"] == 1
    assert state["highlighted_character"] == "Z"

    bottom_boundary = send_action(
        client, headers, session_id, "MOVE_DOWN"
    )
    assert bottom_boundary.json()["highlighted_character"] == "Z"

    right_boundary = send_action(
        client, headers, session_id, "MOVE_RIGHT"
    )
    assert right_boundary.json()["highlighted_character"] == "Z"


def test_selection_space_and_sentence_retrieval(client):
    headers, session_id = create_keyboard_session(client)

    send_action(client, headers, session_id, "MOVE_RIGHT")
    selected = send_action(client, headers, session_id, "SELECT")
    assert selected.status_code == 200
    assert selected.json()["selected_text"] == "B"

    spaced = send_action(client, headers, session_id, "SPACE")
    assert spaced.json()["selected_text"] == "B "

    sentence = client.get(
        f"/keyboard/{session_id}/sentence",
        headers=headers
    )
    assert sentence.status_code == 200
    assert sentence.json()["sentence"] == "B "


def test_backspace_and_clear_sentence(client):
    headers, session_id = create_keyboard_session(client)

    send_action(client, headers, session_id, "SELECT")
    send_action(client, headers, session_id, "SPACE")

    backspace = client.post(
        f"/keyboard/{session_id}/backspace",
        headers=headers
    )
    assert backspace.status_code == 200
    assert backspace.json()["selected_text"] == "A"

    empty_backspace = client.post(
        f"/keyboard/{session_id}/backspace",
        headers=headers
    )
    assert empty_backspace.json()["selected_text"] == ""

    send_action(client, headers, session_id, "SELECT")
    send_action(client, headers, session_id, "SPACE")
    cleared = client.post(
        f"/keyboard/{session_id}/clear",
        headers=headers
    )
    assert cleared.status_code == 200
    assert cleared.json()["selected_text"] == ""
    assert cleared.json()["highlighted_character"] == "A"


def test_keyboard_state_isolated_between_sessions(client):
    first_headers, first_session_id = create_keyboard_session(client)
    second_headers, second_session_id = create_keyboard_session(client)

    send_action(client, first_headers, first_session_id, "SELECT")
    send_action(client, second_headers, second_session_id, "MOVE_RIGHT")

    first_state = get_state(client, first_headers, first_session_id)
    second_state = get_state(client, second_headers, second_session_id)

    assert first_state["selected_text"] == "A"
    assert first_state["highlighted_character"] == "A"
    assert second_state["selected_text"] == ""
    assert second_state["highlighted_character"] == "B"


def test_invalid_inactive_and_foreign_sessions_are_rejected(client):
    headers, session_id = create_keyboard_session(client)
    other_headers, _ = create_keyboard_session(client)

    invalid = client.get(
        "/keyboard/999999/state",
        headers=headers
    )
    assert invalid.status_code == 404

    foreign = client.get(
        f"/keyboard/{session_id}/state",
        headers=other_headers
    )
    assert foreign.status_code == 404

    stopped = client.post(
        f"/keyboard/{session_id}/stop",
        headers=headers
    )
    assert stopped.status_code == 200

    inactive = send_action(
        client,
        headers,
        session_id,
        "SELECT"
    )
    assert inactive.status_code == 400


def test_one_blink_event_inserts_one_character(client):
    headers, session_id = create_keyboard_session(client)

    neutral_metrics = {
        "left_ear": 0.30,
        "right_ear": 0.30,
        "mouth_ratio": 0.20,
        "nose_x": 0.50,
        "nose_y": 0.50
    }

    for sample_id in range(3):
        response = client.post(
            f"/keyboard/{session_id}/detect",
            headers=headers,
            json={"sample_id": sample_id, "metrics": neutral_metrics}
        )
        assert response.status_code == 200

    blink_metrics = {
        **neutral_metrics,
        "left_ear": 0.10,
        "right_ear": 0.10
    }

    first_blink = client.post(
        f"/keyboard/{session_id}/detect",
        headers=headers,
        json={"sample_id": 3, "metrics": blink_metrics}
    )
    assert first_blink.status_code == 200
    assert first_blink.json()["keyboard_action"] == "SELECT"

    held_blink = client.post(
        f"/keyboard/{session_id}/detect",
        headers=headers,
        json={"sample_id": 4, "metrics": blink_metrics}
    )
    assert held_blink.status_code == 200
    assert held_blink.json()["keyboard_action"] == "NONE"

    sentence = client.get(
        f"/keyboard/{session_id}/sentence",
        headers=headers
    )
    assert sentence.status_code == 200
    assert sentence.json()["sentence"] == "A"

    client.post(
        f"/keyboard/{session_id}/stop",
        headers=headers
    )
