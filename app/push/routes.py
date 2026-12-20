"""Authenticated and order-scoped Web Push subscription endpoints."""
from flask import Blueprint, jsonify, request, current_app, send_from_directory
from flask_login import current_user
from app.extensions import csrf
from app.models.base import get_session
from app.models.order import Order
from app.models.rider import Rider
from app.services.push_service import public_key, save_subscription

push_bp = Blueprint("push", __name__)


@push_bp.get("/sw.js")
def customer_admin_service_worker():
    """Root-scoped worker shared by public customers and authenticated admin staff."""
    response = send_from_directory(current_app.static_folder, "sw.js", mimetype="application/javascript")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


@push_bp.get("/api/push/public-key")
def push_public_key():
    return jsonify({"publicKey": public_key()})


@push_bp.post("/api/push/customer/<token>")
@csrf.exempt
def subscribe_customer(token):
    db = get_session()
    order = db.query(Order).filter_by(tracking_token=token).first()
    if not order:
        return jsonify({"error": "Order not found"}), 404
    try:
        save_subscription(db, request.get_json(silent=True) or {}, "customer", order_id=order.id)
        # The order is committed before the tracking page is reachable. Confirm receipt
        # after the customer explicitly enables notifications on this device.
        from app.services.push_service import notify_customer
        sent = notify_customer(
            db, order, "Order received by Megha Hotel",
            f"{order.order_number} has been received. We will keep you updated.",
            f"order-received-{order.id}",
        )
        current_app.logger.info("Customer push subscription saved for order %s; confirmation deliveries=%s", order.order_number, sent)
        return jsonify({"ok": True, "confirmationSent": sent > 0})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@push_bp.post("/api/push/admin")
@csrf.exempt
def subscribe_admin():
    if not current_user.is_authenticated or not current_user.has_role("super_admin", "manager", "cashier", "waiter", "kitchen"):
        return jsonify({"error": "Admin login required"}), 401
    db = get_session()
    try:
        save_subscription(db, request.get_json(silent=True) or {}, "admin", user_id=current_user.id)
        return jsonify({"ok": True})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@push_bp.post("/api/push/rider")
@csrf.exempt
def subscribe_rider():
    from flask import session
    rider_id = session.get("rider_id")
    if not rider_id:
        return jsonify({"error": "Rider login required"}), 401
    db = get_session()
    rider = db.get(Rider, rider_id)
    if not rider or not rider.is_active:
        return jsonify({"error": "Rider account unavailable"}), 401
    try:
        save_subscription(db, request.get_json(silent=True) or {}, "rider", rider_id=rider.id)
        return jsonify({"ok": True})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@push_bp.get("/admin/sw.js")
def admin_service_worker():
    """Admin-only worker keeps its push endpoint separate from the public app."""
    response = send_from_directory(current_app.static_folder, "admin-sw.js", mimetype="application/javascript")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/admin/"
    return response
