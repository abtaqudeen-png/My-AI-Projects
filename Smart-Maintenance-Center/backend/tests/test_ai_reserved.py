"""Reserved AI assistant seams: honest disabled state, no fake replies.

The AI phase is not enabled (no provider, no key). These tests pin the
contract the frontend already uses so enabling a provider later needs
no UI change, and pin that chat storage is scoped per customer.
"""

from helpers import login, make_admin, make_customer, make_technician


def test_ai_status_requires_login_and_reports_disabled(client, db_session):
    make_customer(db_session, "cust1")
    assert client.get("/api/ai/status").status_code == 401

    cust_h = login(client, "cust1", "customer")
    response = client.get("/api/ai/status", headers=cust_h)
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is False
    assert body["feature"] == "customer_chat"
    assert "ML" in body["message"] and "LLM" in body["message"]


def test_ai_chat_is_customer_only_and_never_fakes_a_reply(
    client, db_session
):
    make_admin(db_session)
    make_technician(db_session, "tech1")
    make_customer(db_session, "cust1")

    cust_h = login(client, "cust1", "customer")
    response = client.post(
        "/api/ai/chat",
        json={"message": "عندي تسرب مياه، ما الحل؟"},
        headers=cust_h,
    )
    # 501 with an honest Arabic message -- not an invented assistant reply.
    assert response.status_code == 501
    assert "غير مفعّلة" in response.json()["detail"]

    for username, role in [("tech1", "technician"), ("admin1", "admin")]:
        headers = login(client, username, role)
        assert client.post(
            "/api/ai/chat", json={"message": "مرحبًا"}, headers=headers
        ).status_code == 403

    assert client.post(
        "/api/ai/chat", json={"message": "مرحبًا"}
    ).status_code == 401


def test_ai_chat_storage_is_scoped_to_one_customer(db_session):
    from app.models.ai_conversation import (
        AiConversation,
        AiMessage,
        AiMessageSender,
    )

    ahmed = make_customer(db_session, "ahmed")
    other = make_customer(db_session, "cust2")

    conversation = AiConversation(customer_id=ahmed.id, title="تسرب مياه")
    db_session.add(conversation)
    db_session.flush()
    db_session.add_all(
        [
            AiMessage(
                conversation_id=conversation.id,
                sender=AiMessageSender.CUSTOMER,
                content="عندي تسرب مياه",
            ),
            AiMessage(
                conversation_id=conversation.id,
                sender=AiMessageSender.ASSISTANT,
                content="رد محفوظ للمستقبل",
            ),
        ]
    )
    db_session.commit()

    # The conversation belongs to Ahmed only; the other customer has none.
    assert (
        db_session.query(AiConversation)
        .filter(AiConversation.customer_id == ahmed.id)
        .count()
        == 1
    )
    assert (
        db_session.query(AiConversation)
        .filter(AiConversation.customer_id == other.id)
        .count()
        == 0
    )
    messages = (
        db_session.query(AiMessage)
        .filter(AiMessage.conversation_id == conversation.id)
        .order_by(AiMessage.id)
        .all()
    )
    assert [m.sender for m in messages] == [
        AiMessageSender.CUSTOMER,
        AiMessageSender.ASSISTANT,
    ]
