"""Phase 2: comments (shared/internal), attachments, rating, reopen.

Visibility must match ticket visibility exactly: customer owner,
currently assigned technician, admin. Former technicians and other
customers get 404 everywhere; internal notes never reach the
customer (list, history, or notifications).
"""

from datetime import datetime, timedelta, timezone

from helpers import (
    create_ticket,
    login,
    make_admin,
    make_customer,
    make_technician,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.4\n" + b"1 0 obj\n<<>>\nendobj\n%%EOF\n"
FAKE = b"MZ\x90\x00" + b"\x00" * 64


def setup_one_tech(db_session):
    admin = make_admin(db_session)
    tech = make_technician(db_session, "tech1")
    customer = make_customer(db_session, "cust1")
    return admin, tech, customer


def complete_ticket(client, ticket_id, tech_headers):
    for action in ("accept", "start", "complete"):
        response = client.post(
            f"/api/tickets/{ticket_id}/{action}", headers=tech_headers
        )
        assert response.status_code == 200, (action, response.text)
    return response.json()


def notifications(client, headers):
    response = client.get("/api/notifications", headers=headers)
    assert response.status_code == 200
    return response.json()


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

def test_shared_comments_visible_to_all_parties_with_notifications(
    client, db_session
):
    setup_one_tech(db_session)
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    other_cust_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]

    created = client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "متى سيصل الفني؟"},
        headers=cust_h,
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["visibility"] == "shared"
    assert body["author_role"] == "customer"
    assert body["author_name"]

    for headers in (cust_h, tech_h, admin_h):
        listed = client.get(
            f"/api/tickets/{tid}/comments", headers=headers
        ).json()
        assert [c["body"] for c in listed] == ["متى سيصل الفني؟"]

    # Other parties notified, author not, body never quoted.
    for headers in (tech_h, admin_h):
        notes = [
            n for n in notifications(client, headers)
            if n["type"] == "ticket_comment"
        ]
        assert len(notes) == 1
        assert "متى سيصل الفني؟" not in notes[0]["message"]
    assert not [
        n for n in notifications(client, cust_h)
        if n["type"] == "ticket_comment"
    ]

    # Isolation: another customer cannot see or post.
    assert client.get(
        f"/api/tickets/{tid}/comments", headers=other_cust_h
    ).status_code == 404
    assert client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "تدخل"}, headers=other_cust_h,
    ).status_code == 404
    assert client.get(f"/api/tickets/{tid}/comments").status_code == 401

    # Append-only: no edit/delete endpoints exist.
    cid = body["id"]
    assert client.patch(
        f"/api/tickets/{tid}/comments/{cid}",
        json={"body": "معدل"}, headers=cust_h,
    ).status_code in (404, 405)
    assert client.delete(
        f"/api/tickets/{tid}/comments/{cid}", headers=cust_h
    ).status_code in (404, 405)


def test_internal_notes_never_reach_customer(client, db_session):
    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]

    # Customer cannot post internal notes.
    assert client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "سري", "visibility": "internal"},
        headers=cust_h,
    ).status_code == 403

    created = client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "يحتاج قطعة غيار من المستودع", "visibility": "internal"},
        headers=tech_h,
    )
    assert created.status_code == 201, created.text
    assert created.json()["visibility"] == "internal"

    # Admin and technician see it; customer sees neither the note nor
    # a history entry nor a notification about it.
    assert len(client.get(
        f"/api/tickets/{tid}/comments", headers=admin_h
    ).json()) == 1
    assert client.get(
        f"/api/tickets/{tid}/comments", headers=cust_h
    ).json() == []
    cust_history = client.get(
        f"/api/tickets/{tid}/history", headers=cust_h
    ).json()
    assert all(
        "داخلية" not in (entry["details"] or "")
        for entry in cust_history
    )
    assert all(
        entry["event_type"] != "comment_added" for entry in cust_history
    )
    admin_history = client.get(
        f"/api/tickets/{tid}/history", headers=admin_h
    ).json()
    assert any(
        entry["event_type"] == "comment_added" for entry in admin_history
    )
    assert not [
        n for n in notifications(client, cust_h)
        if "داخلية" in n["title"] or "داخلية" in n["message"]
    ]
    # Admin was notified about the internal note.
    assert [
        n for n in notifications(client, admin_h)
        if n["type"] == "ticket_comment"
    ]


def test_former_technician_loses_comment_and_attachment_access(
    client, db_session
):
    make_admin(db_session)
    make_technician(db_session, "tech1")
    make_technician(db_session, "tech2")
    make_customer(db_session, "cust1")
    cust_h = login(client, "cust1", "customer")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]
    first = "tech1" if ticket["technician_id"] else "tech2"
    # Determine assigned technician username from the ticket payload.
    from app.models.user import User

    assigned = db_session.get(User, ticket["technician_id"])
    first = assigned.username
    first_h = login(client, first, "technician")

    assert client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "بدأت الفحص"}, headers=first_h,
    ).status_code == 201
    upload = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("before.png", PNG, "image/png")},
        data={"category": "before"},
        headers=first_h,
    )
    assert upload.status_code == 201, upload.text
    attachment_id = upload.json()["id"]

    reassigned = client.post(
        f"/api/tickets/{tid}/reassign",
        json={"reason": "إعادة إسناد للاختبار"}, headers=admin_h,
    )
    assert reassigned.status_code == 200, reassigned.text
    assert reassigned.json()["technician_id"] != ticket["technician_id"]

    # Former technician: thread, attachments, download, rating all 404.
    assert client.get(
        f"/api/tickets/{tid}/comments", headers=first_h
    ).status_code == 404
    assert client.post(
        f"/api/tickets/{tid}/comments",
        json={"body": "ما زلت هنا"}, headers=first_h,
    ).status_code == 404
    assert client.get(
        f"/api/tickets/{tid}/attachments", headers=first_h
    ).status_code == 404
    assert client.get(
        f"/api/tickets/{tid}/attachments/{attachment_id}/download",
        headers=first_h,
    ).status_code == 404
    assert client.get(
        f"/api/tickets/{tid}/ratings", headers=first_h
    ).status_code == 404


def test_comments_on_completed_and_cancelled(client, db_session):
    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")

    ticket = create_ticket(client, cust_h)
    complete_ticket(client, ticket["id"], tech_h)
    # Follow-up comments allowed after completion.
    assert client.post(
        f"/api/tickets/{ticket['id']}/comments",
        json={"body": "شكرًا، عاد كل شيء طبيعيًا"}, headers=cust_h,
    ).status_code == 201

    other = create_ticket(
        client, cust_h,
        description="يوجد تسرب مياه آخر أسفل المغسلة في المطبخ منذ أمس",
    )
    cancelled = client.post(
        f"/api/tickets/{other['id']}/cancel",
        json={"reason": "لم تعد هناك حاجة"}, headers=cust_h,
    )
    assert cancelled.status_code == 200, cancelled.text
    # Shared blocked for everyone on cancelled.
    for headers in (cust_h, tech_h, admin_h):
        assert client.post(
            f"/api/tickets/{other['id']}/comments",
            json={"body": "تعليق"}, headers=headers,
        ).status_code == 409
    # Technician internal also blocked; admin internal allowed.
    assert client.post(
        f"/api/tickets/{other['id']}/comments",
        json={"body": "ملاحظة", "visibility": "internal"},
        headers=tech_h,
    ).status_code == 409
    assert client.post(
        f"/api/tickets/{other['id']}/comments",
        json={"body": "أُلغي بطلب العميل", "visibility": "internal"},
        headers=admin_h,
    ).status_code == 201
    assert client.get(
        f"/api/tickets/{other['id']}/comments", headers=cust_h
    ).json() == []


# ---------------------------------------------------------------------------
# Attachments
# ---------------------------------------------------------------------------

def test_attachment_upload_download_and_isolation(client, db_session):
    setup_one_tech(db_session)
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    other_cust_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]

    # Path traversal in the name is sanitized; type from magic bytes
    # even when the name lies about the extension.
    upload = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("../../etc/evil.exe", PNG, "application/x-msdownload")},
        data={"category": "before"},
        headers=cust_h,
    )
    assert upload.status_code == 201, upload.text
    meta = upload.json()
    assert meta["content_type"] == "image/png"
    assert meta["is_image"] is True
    assert meta["category"] == "before"
    assert "/" not in meta["original_filename"]
    assert meta["uploader_role"] == "customer"

    pdf = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("report.pdf", PDF, "application/pdf")},
        data={"category": "after"},
        headers=tech_h,
    )
    assert pdf.status_code == 201, pdf.text
    assert pdf.json()["is_image"] is False

    listed = client.get(
        f"/api/tickets/{tid}/attachments", headers=tech_h
    ).json()
    assert listed["max_per_ticket"] == 20
    assert listed["max_file_bytes"] == 5 * 1024 * 1024
    assert [a["category"] for a in listed["attachments"]] == [
        "before", "after",
    ]

    for headers in (cust_h, tech_h, admin_h):
        download = client.get(
            f"/api/tickets/{tid}/attachments/{meta['id']}/download",
            headers=headers,
        )
        assert download.status_code == 200
        assert download.content == PNG
        assert download.headers["x-content-type-options"] == "nosniff"
    # No public access, no other-customer access.
    assert client.get(
        f"/api/tickets/{tid}/attachments/{meta['id']}/download"
    ).status_code == 401
    assert client.get(
        f"/api/tickets/{tid}/attachments/{meta['id']}/download",
        headers=other_cust_h,
    ).status_code == 404
    assert client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("x.png", PNG, "image/png")},
        data={"category": "other"}, headers=other_cust_h,
    ).status_code == 404


def test_attachment_validation_caps_and_delete_permissions(
    client, db_session, monkeypatch
):
    from app.core.config import settings

    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]

    # Fake image (executable bytes) rejected by magic-byte check.
    fake = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("photo.png", FAKE, "image/png")},
        data={"category": "before"}, headers=cust_h,
    )
    assert fake.status_code == 422
    assert "غير مدعوم" in fake.json()["detail"]

    # Empty file rejected.
    assert client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("empty.png", b"", "image/png")},
        data={"category": "before"}, headers=cust_h,
    ).status_code == 422

    # Per-file size cap (shrunk for the test).
    monkeypatch.setattr(settings, "ATTACHMENT_MAX_BYTES", 32)
    too_big = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("big.png", PNG, "image/png")},
        data={"category": "before"}, headers=cust_h,
    )
    assert too_big.status_code == 413
    monkeypatch.setattr(settings, "ATTACHMENT_MAX_BYTES", 5 * 1024 * 1024)

    # Per-ticket count cap (shrunk for the test).
    monkeypatch.setattr(settings, "ATTACHMENT_MAX_PER_TICKET", 1)
    first = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("a.png", PNG, "image/png")},
        data={"category": "before"}, headers=tech_h,
    )
    assert first.status_code == 201, first.text
    second = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("b.png", PNG, "image/png")},
        data={"category": "after"}, headers=cust_h,
    )
    assert second.status_code == 409
    monkeypatch.setattr(settings, "ATTACHMENT_MAX_PER_TICKET", 20)

    attachment_id = first.json()["id"]
    # Customer (not uploader) cannot delete the technician's file.
    assert client.delete(
        f"/api/tickets/{tid}/attachments/{attachment_id}",
        headers=cust_h,
    ).status_code == 403
    # Admin can delete anyone's, with audit.
    assert client.delete(
        f"/api/tickets/{tid}/attachments/{attachment_id}",
        headers=admin_h,
    ).status_code == 204
    audit = client.get(
        "/api/admin/audit-log?action=ticket.attachment_deleted",
        headers=admin_h,
    ).json()
    assert len(audit) == 1
    assert client.get(
        f"/api/tickets/{tid}/attachments/{attachment_id}/download",
        headers=admin_h,
    ).status_code == 404

    # Uploader can delete their own.
    own = client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("mine.pdf", PDF, "application/pdf")},
        data={"category": "other"}, headers=cust_h,
    ).json()
    assert client.delete(
        f"/api/tickets/{tid}/attachments/{own['id']}", headers=cust_h
    ).status_code == 204


def test_attachment_on_cancelled_ticket(client, db_session):
    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]
    assert client.post(
        f"/api/tickets/{tid}/cancel",
        json={"reason": "إلغاء للاختبار"}, headers=cust_h,
    ).status_code == 200
    for headers in (cust_h, tech_h):
        assert client.post(
            f"/api/tickets/{tid}/attachments",
            files={"file": ("a.png", PNG, "image/png")},
            data={"category": "other"}, headers=headers,
        ).status_code == 409
    assert client.post(
        f"/api/tickets/{tid}/attachments",
        files={"file": ("a.png", PNG, "image/png")},
        data={"category": "other"}, headers=admin_h,
    ).status_code == 201


# ---------------------------------------------------------------------------
# Rating
# ---------------------------------------------------------------------------

def test_rating_rules_edit_and_admin_stats(client, db_session):
    setup_one_tech(db_session)
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    other_cust_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]

    # Not completed yet.
    assert client.post(
        f"/api/tickets/{tid}/rating", json={"stars": 5}, headers=cust_h
    ).status_code == 409

    complete_ticket(client, tid, tech_h)

    # Only the customer owner rates.
    assert client.post(
        f"/api/tickets/{tid}/rating", json={"stars": 5}, headers=tech_h
    ).status_code == 403
    assert client.post(
        f"/api/tickets/{tid}/rating", json={"stars": 5}, headers=admin_h
    ).status_code == 403
    assert client.post(
        f"/api/tickets/{tid}/rating",
        json={"stars": 5}, headers=other_cust_h,
    ).status_code == 404
    # Stars range enforced.
    for stars in (0, 6):
        assert client.post(
            f"/api/tickets/{tid}/rating",
            json={"stars": stars}, headers=cust_h,
        ).status_code == 422

    rated = client.post(
        f"/api/tickets/{tid}/rating",
        json={"stars": 4, "comment": "عمل جيد"}, headers=cust_h,
    )
    assert rated.status_code == 200, rated.text
    assert rated.json()["stars"] == 4
    assert rated.json()["completion_number"] == 1
    assert rated.json()["technician_name"]

    # Editable until reopen: same row updated, not duplicated.
    edited = client.post(
        f"/api/tickets/{tid}/rating",
        json={"stars": 5, "comment": "ممتاز"}, headers=cust_h,
    )
    assert edited.json()["id"] == rated.json()["id"]
    assert edited.json()["stars"] == 5
    for headers in (cust_h, tech_h, admin_h):
        ratings = client.get(
            f"/api/tickets/{tid}/ratings", headers=headers
        ).json()
        assert len(ratings) == 1
        assert ratings[0]["stars"] == 5

    # Rating never rewrites classification/SLA.
    after = client.get(f"/api/tickets/{tid}", headers=admin_h).json()
    assert after["severity"] == ticket["severity"]
    assert after["priority"] == ticket["priority"]

    stats = client.get("/api/admin/stats", headers=admin_h).json()
    assert stats["ratings_count"] == 1
    assert stats["ratings_average"] == 5.0
    workload = stats["technician_workloads"][0]
    assert workload["rating_count"] == 1
    assert workload["rating_average"] == 5.0


# ---------------------------------------------------------------------------
# Reopen
# ---------------------------------------------------------------------------

def test_reopen_full_cycle_preserves_rating_and_recomputes_sla(
    client, db_session
):
    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]
    completed = complete_ticket(client, tid, tech_h)
    assert completed["completion_count"] == 1
    client.post(
        f"/api/tickets/{tid}/rating",
        json={"stars": 3, "comment": "عاد التسرب"}, headers=cust_h,
    )

    # Reason mandatory.
    assert client.post(
        f"/api/tickets/{tid}/reopen", json={"reason": ""},
        headers=cust_h,
    ).status_code == 422
    # Technician cannot reopen.
    assert client.post(
        f"/api/tickets/{tid}/reopen",
        json={"reason": "سبب كافٍ"}, headers=tech_h,
    ).status_code == 403

    before = datetime.now(timezone.utc)
    reopened = client.post(
        f"/api/tickets/{tid}/reopen",
        json={"reason": "عاد تسرب المياه من جديد"}, headers=cust_h,
    )
    assert reopened.status_code == 200, reopened.text
    data = reopened.json()
    assert data["reopen_count"] == 1
    assert data["last_reopen_reason"] == "عاد تسرب المياه من جديد"
    assert data["completed_at"] is None
    # Re-enters lifecycle via assignment machinery: the only
    # technician (the previous one, eligible again) is re-assigned
    # with a fresh pending assignment to accept.
    assert data["status"] == "assigned"
    assert data["technician_id"] == ticket["technician_id"]
    assignments = client.get(
        f"/api/tickets/{tid}/assignments", headers=admin_h
    ).json()
    assert [a["status"] for a in assignments] == ["completed", "pending"]
    # SLA recomputed from reopen, escalation reset.
    resolution_due = datetime.fromisoformat(data["resolution_due_at"])
    assert resolution_due > before + timedelta(hours=1)
    assert data["sla_escalation_level"] == 0
    assert data["responded_at"] is None

    # Previous rating preserved, marked pre-reopen; cannot rate now.
    ratings = client.get(f"/api/tickets/{tid}/ratings", headers=cust_h).json()
    assert len(ratings) == 1
    assert ratings[0]["is_pre_reopen"] is True
    assert ratings[0]["stars"] == 3
    assert client.post(
        f"/api/tickets/{tid}/rating", json={"stars": 5}, headers=cust_h
    ).status_code == 409

    # History + audit + notifications carry the reopen.
    history = client.get(f"/api/tickets/{tid}/history", headers=cust_h).json()
    reopen_entries = [h for h in history if h["event_type"] == "reopened"]
    assert len(reopen_entries) == 1
    assert "عاد تسرب المياه" in reopen_entries[0]["details"]
    audit = client.get(
        "/api/admin/audit-log?action=ticket.reopened", headers=admin_h
    ).json()
    assert len(audit) == 1
    assert audit[0]["reason"] == "عاد تسرب المياه من جديد"
    assert [
        n for n in notifications(client, admin_h)
        if n["type"] == "ticket_reopened"
    ]

    # Second completion can be rated again as a new row.
    complete_ticket(client, tid, tech_h)
    second = client.post(
        f"/api/tickets/{tid}/rating",
        json={"stars": 5}, headers=cust_h,
    )
    assert second.status_code == 200, second.text
    assert second.json()["completion_number"] == 2
    assert second.json()["is_pre_reopen"] is False
    ratings = client.get(f"/api/tickets/{tid}/ratings", headers=admin_h).json()
    assert [(r["completion_number"], r["stars"]) for r in ratings] == [
        (1, 3), (2, 5),
    ]
    stats = client.get("/api/admin/stats", headers=admin_h).json()
    assert stats["ratings_count"] == 2
    assert stats["ratings_average"] == 4.0


def test_reopen_window_admin_anytime_and_cancelled_blocked(
    client, db_session
):
    from app.models.ticket import Ticket

    setup_one_tech(db_session)
    make_customer(db_session, "cust2")
    cust_h = login(client, "cust1", "customer")
    other_cust_h = login(client, "cust2", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")
    ticket = create_ticket(client, cust_h)
    tid = ticket["id"]
    complete_ticket(client, tid, tech_h)

    # Another customer cannot reopen (404, existence not leaked).
    assert client.post(
        f"/api/tickets/{tid}/reopen",
        json={"reason": "سبب كافٍ"}, headers=other_cust_h,
    ).status_code == 404

    # Push completion beyond the 14-day customer window.
    row = db_session.get(Ticket, tid)
    row.completed_at = datetime.now(timezone.utc) - timedelta(days=15)
    db_session.commit()
    late = client.post(
        f"/api/tickets/{tid}/reopen",
        json={"reason": "عادت المشكلة"}, headers=cust_h,
    )
    assert late.status_code == 409
    assert "مهلة إعادة الفتح" in late.json()["detail"]

    # Admin may reopen anytime.
    reopened = client.post(
        f"/api/tickets/{tid}/reopen",
        json={"reason": "إعادة فتح من الإدارة"}, headers=admin_h,
    )
    assert reopened.status_code == 200, reopened.text
    # Customer notified of the admin reopen.
    assert [
        n for n in notifications(client, cust_h)
        if n["type"] == "ticket_reopened"
    ]

    # Cancelled cannot reopen, for customer or admin.
    other = create_ticket(
        client, cust_h,
        description="يوجد تسرب مياه آخر أسفل المغسلة في المطبخ منذ أمس",
    )
    client.post(
        f"/api/tickets/{other['id']}/cancel",
        json={"reason": "إلغاء"}, headers=cust_h,
    )
    for headers in (cust_h, admin_h):
        blocked = client.post(
            f"/api/tickets/{other['id']}/reopen",
            json={"reason": "سبب كافٍ"}, headers=headers,
        )
        assert blocked.status_code == 409
        assert "ملغى" in blocked.json()["detail"]

    # Open (not completed) tickets cannot reopen either.
    open_ticket = create_ticket(
        client, cust_h,
        description="يوجد تسرب مياه ثالث أسفل المغسلة في الحمام منذ اليوم",
    )
    assert client.post(
        f"/api/tickets/{open_ticket['id']}/reopen",
        json={"reason": "سبب كافٍ"}, headers=cust_h,
    ).status_code == 409


def test_critical_reopen_keeps_admin_bypass(client, db_session):
    setup_one_tech(db_session)
    cust_h = login(client, "cust1", "customer")
    tech_h = login(client, "tech1", "technician")
    admin_h = login(client, "admin1", "admin")

    critical = create_ticket(
        client, cust_h,
        description="يوجد تسرب غاز قوي ورائحة غاز شديدة في المطبخ الآن",
    )
    assert critical["severity"] == "critical"
    assert critical["status"] == "new"
    assert critical["technician_id"] is None

    # Admin assigns manually, technician completes.
    assigned = client.post(
        f"/api/tickets/{critical['id']}/assign", headers=admin_h
    )
    assert assigned.status_code == 200, assigned.text
    complete_ticket(client, critical["id"], tech_h)

    reopened = client.post(
        f"/api/tickets/{critical['id']}/reopen",
        json={"reason": "عادت رائحة الغاز"}, headers=cust_h,
    )
    assert reopened.status_code == 200, reopened.text
    data = reopened.json()
    # Critical bypass preserved: no auto-assignment on reopen.
    assert data["status"] == "new"
    assert data["technician_id"] is None
    assert data["severity"] == "critical"
    assert data["severity_floor"] == "critical"
