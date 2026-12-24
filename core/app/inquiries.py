"""Tenant-scoped calls, correction snapshots and callback-only work."""

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .database import session


def customer_for(conn, business, buyer):
    customer = conn.execute(
        """INSERT INTO customers(business_id,full_name,phone,email) VALUES (%s,%s,%s,%s)
        ON CONFLICT(business_id,phone) DO NOTHING RETURNING id""",
        (business, buyer.full_name, buyer.phone, buyer.email),
    ).fetchone()
    if customer:
        return customer["id"], True
    return conn.execute(
        """SELECT id FROM customers WHERE business_id=%s AND phone=%s""",
        (business, buyer.phone),
    ).fetchone()["id"], False


def new_call(conn, business, data):
    customer, created = customer_for(conn, business, data.buyer)
    call = conn.execute(
        """INSERT INTO calls
        (business_id,customer_id,external_id,source,contact,input_revision)
        VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
        (
            business,
            customer,
            data.call_id,
            data.source,
            Jsonb(data.buyer.model_dump()),
            data.input_revision,
        ),
    ).fetchone()
    return call["id"], customer, created


def callback(conn, business, data):
    call, _, _ = new_call(conn, business, data)
    row = conn.execute(
        """INSERT INTO callback_requests(business_id,call_id,event_id)
            VALUES (%s,%s,%s) RETURNING id,status""",
        (business, call, data.event_id),
    ).fetchone()
    return dict(
        business=business,
        callback_id=str(row["id"]),
        status=row["status"],
        input_revision=data.input_revision,
        duplicate=False,
        confirmed=False,
    )


def callback_queue(business, ref=None):
    with session(business, readonly=True) as conn:
        sql = """SELECT q.id AS callback_id,q.status,q.created_at,k.external_id AS call_id,
            k.source,k.contact AS buyer,k.input_revision,false AS confirmed
            FROM callback_requests q JOIN calls k ON (k.business_id,k.id)=(q.business_id,q.call_id)
            WHERE q.business_id=%s"""
        if ref is None:
            return conn.execute(
                sql + " ORDER BY q.created_at,q.id LIMIT 100", (business,)
            ).fetchall()
        row = conn.execute(sql + " AND q.id=%s", (business, ref)).fetchone()
        if not row:
            raise HTTPException(404, "Callback not found")
        return row


def reconcile(business, data):
    # A consistent, contact-free read. The queried event may have lost its reply.
    with session(business, readonly=True) as conn:
        row = conn.execute(
            """SELECT k.input_revision,a.id AS appointment_id,a.revision,
            r.id AS approval_id,q.id AS callback_id,coalesce(a.status,q.status) AS status,
            coalesce(e.response->>'appointment_id'=a.id::text OR
                e.response->>'callback_id'=q.id::text,false) AS event_recorded,
            false AS confirmed
            FROM calls k LEFT JOIN appointments a ON (k.business_id,k.id)=(a.business_id,a.call_id)
            LEFT JOIN approval_requests r ON (a.business_id,a.id,a.revision)=
                (r.business_id,r.appointment_id,r.revision)
            LEFT JOIN callback_requests q ON (k.business_id,k.id)=(q.business_id,q.call_id)
            LEFT JOIN events e ON e.business_id=k.business_id AND e.event_id=%s
            WHERE k.business_id=%s AND k.external_id=%s AND k.source=%s""",
            (data.event_id, business, data.call_id, data.source),
        ).fetchone()
        if not row or not row["status"]:
            raise HTTPException(404, "Inquiry not found")
        return row


def apply_snapshot(conn, business, a, data):
    k = conn.execute(
        """SELECT * FROM calls WHERE business_id=%s AND id=%s FOR UPDATE""",
        (business, a["call_id"]),
    ).fetchone()
    if k["external_id"] != data.call_id or k["source"] != data.source:
        raise HTTPException(409, "Call or source does not match")
    if (
        data.expected_revision != a["revision"]
        or data.input_revision <= k["input_revision"]
    ):
        raise HTTPException(409, "Stale revision. Reconcile before resubmitting")
    customer, _ = customer_for(conn, business, data.buyer)
    conn.execute(
        """UPDATE calls SET contact=%s,customer_id=%s,input_revision=%s
        WHERE business_id=%s AND id=%s""",
        (
            Jsonb(data.buyer.model_dump()),
            customer,
            data.input_revision,
            business,
            k["id"],
        ),
    )
    a.update(
        listing_ref=data.listing_ref,
        agent=data.agent,
        starts_at=data.slots[0],
        alternatives=[t.isoformat() for t in data.slots[1:]],
    )
