from session_inventory import InfraiClient, inventory_and_sign_out_others


def test_sign_out_others_keeps_the_current_property_manager_session():
    client = InfraiClient("test-key")
    revoked = []
    client.list_sessions = lambda user_id: [
        {"session_id": "tablet"},
        {"session_id": "office"},
        {"session_id": "phone"},
    ]
    client.revoke_session = lambda session_id: revoked.append(session_id)

    result = inventory_and_sign_out_others(client, "manager-7", "office")

    assert revoked == ["tablet", "phone"]
    assert [(item.session_id, item.label) for item in result] == [
        ("tablet", "revoked"),
        ("office", "current"),
        ("phone", "revoked"),
    ]
