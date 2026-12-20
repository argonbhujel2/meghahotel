"""Scoped Web Push delivery for Megha Hotel."""
import json
import os
from flask import current_app, url_for
from app.models.push_subscription import PushSubscription


def public_key():
    return os.environ.get("VAPID_PUBLIC_KEY", "").strip()


def save_subscription(db, data, audience, user_id=None, rider_id=None, order_id=None):
    """Upsert by endpoint: SQLite enforces endpoint uniqueness across all audiences."""
    sub = data.get("subscription") or data
    endpoint = (sub.get("endpoint") or "").strip()
    keys = sub.get("keys") or {}
    p256dh, auth = keys.get("p256dh"), keys.get("auth")
    if not endpoint.startswith("https://") or not p256dh or not auth:
        raise ValueError("Invalid push subscription.")

    try:
        # The endpoint is globally unique in the deployed SQLite database.
        # Reuse an existing row instead of inserting a duplicate for this login.
        row = db.query(PushSubscription).filter_by(endpoint=endpoint).first()
        if row is None:
            row = PushSubscription(endpoint=endpoint, p256dh=p256dh, auth=auth)
            db.add(row)
        row.p256dh = p256dh
        row.auth = auth
        row.audience = audience
        row.user_id = user_id
        row.rider_id = rider_id
        row.order_id = order_id
        db.commit()
        return row
    except Exception:
        db.rollback()
        # Handle a concurrent request that inserted the same endpoint.
        row = db.query(PushSubscription).filter_by(endpoint=endpoint).first()
        if row is None:
            raise
        row.p256dh = p256dh
        row.auth = auth
        row.audience = audience
        row.user_id = user_id
        row.rider_id = rider_id
        row.order_id = order_id
        db.commit()
        return row


def send_to(db, audience, title, body, url="/", user_id=None, rider_id=None, order_id=None, tag=None, sound="order-confirmed"):
    private_key = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
    subject = os.environ.get("VAPID_CLAIMS_SUB", "").strip()
    if not public_key() or not private_key or not subject:
        current_app.logger.info("Web Push skipped: VAPID keys are not configured.")
        return 0
    query = db.query(PushSubscription).filter_by(audience=audience)
    if user_id is not None: query = query.filter_by(user_id=user_id)
    if rider_id is not None: query = query.filter_by(rider_id=rider_id)
    if order_id is not None: query = query.filter_by(order_id=order_id)
    rows = query.all()
    if not rows:
        current_app.logger.warning("Web Push has no subscriptions: audience=%s user_id=%s rider_id=%s order_id=%s", audience, user_id, rider_id, order_id)
    sent = 0
    try:
        from pywebpush import webpush, WebPushException
    except Exception:
        current_app.logger.exception("pywebpush is unavailable.")
        return 0
    for row in rows:
        try:
            webpush(
                subscription_info={"endpoint": row.endpoint, "keys": {"p256dh": row.p256dh, "auth": row.auth}},
                data=json.dumps({"title": title, "body": body, "url": url, "tag": tag or "megha-" + audience, "audience": audience, "sound": sound}),
                vapid_private_key=private_key,
                vapid_claims={"sub": subject},
                ttl=86400,
            )
            sent += 1
        except WebPushException as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status in (404, 410):
                db.delete(row)
            current_app.logger.warning("Push delivery failed (%s): %s", status, exc)
        except Exception:
            current_app.logger.exception("Push delivery failed.")
    try: db.commit()
    except Exception: db.rollback()
    current_app.logger.info("Web Push delivery summary: audience=%s sent=%s attempted=%s", audience, sent, len(rows))
    return sent


def notify_admin_new_order(db, order):
    return send_to(db, "admin", "New order received", f"{order.order_number} · Rs. {order.total_paisa / 100:.2f}", "/admin/orders", tag=f"new-order-{order.id}", sound="new-order")


def notify_customer(db, order, title, body, tag):
    message = (str(title) + " " + str(body)).lower()
    sound = "order-picked-up" if "pick" in message else ("order-delivered" if "deliver" in message else ("rider-assigned" if "rider" in message or "assigned" in message else "order-confirmed"))
    return send_to(db, "customer", title, body, f"/track/{order.tracking_token}", order_id=order.id, tag=tag, sound=sound)


def notify_rider_assignment(db, order, rider):
    if rider:
        return send_to(db, "rider", "New delivery assigned", f"{order.order_number} · Open your rider dashboard", "/rider/", rider_id=rider.id, tag=f"rider-assigned-{order.id}", sound="rider-assigned")
    return 0
