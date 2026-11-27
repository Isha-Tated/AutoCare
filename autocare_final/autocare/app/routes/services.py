from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import ServiceRecord, Vehicle
from app.schemas import ServiceSchema
from app.utils import ApiError, current_user_id, get_owned_vehicle, paginate

bp = Blueprint("services", __name__, url_prefix="/api")


@bp.post("/vehicles/<int:vehicle_id>/services")
@jwt_required()
def add_service(vehicle_id):
    v = get_owned_vehicle(vehicle_id)
    data = ServiceSchema().load(request.get_json(silent=True) or {})
    if data["next_service_date"] and data["next_service_date"] < data["service_date"]:
        raise ApiError("next_service_date cannot be before service_date.", 422)
    rec = ServiceRecord(vehicle_id=v.id, **data)
    if data["mileage"] and data["mileage"] > v.mileage:
        v.mileage = data["mileage"]  # keep odometer in sync
    db.session.add(rec)
    db.session.commit()
    return jsonify(rec.to_dict()), 201


@bp.get("/vehicles/<int:vehicle_id>/services")
@jwt_required()
def list_services(vehicle_id):
    get_owned_vehicle(vehicle_id)
    q = ServiceRecord.query.filter_by(vehicle_id=vehicle_id)
    if request.args.get("service_type"):
        q = q.filter(ServiceRecord.service_type.ilike(f"%{request.args['service_type']}%"))
    return jsonify(paginate(q.order_by(ServiceRecord.service_date.desc())))


def _get_owned_service(service_id):
    rec = (ServiceRecord.query.join(Vehicle)
           .filter(ServiceRecord.id == service_id, Vehicle.owner_id == current_user_id()).first())
    if rec is None:
        raise ApiError("Service record not found.", 404)
    return rec


@bp.patch("/services/<int:service_id>")
@jwt_required()
def update_service(service_id):
    rec = _get_owned_service(service_id)
    data = ServiceSchema(partial=True).load(request.get_json(silent=True) or {})
    for k, val in data.items():
        setattr(rec, k, val)
    db.session.commit()
    return jsonify(rec.to_dict())


@bp.delete("/services/<int:service_id>")
@jwt_required()
def delete_service(service_id):
    db.session.delete(_get_owned_service(service_id))
    db.session.commit()
    return "", 204


@bp.get("/maintenance/upcoming")
@jwt_required()
def upcoming_maintenance():
    """Services due within ?days= (default 30). Overdue ones are included and flagged."""
    days = request.args.get("days", 30, type=int)
    today = date.today()
    # latest service per vehicle decides whether maintenance is pending
    rows = []
    for v in Vehicle.query.filter_by(owner_id=current_user_id()).filter(Vehicle.status != "retired"):
        latest = next((s for s in v.services if s.next_service_date), None)
        if latest and latest.next_service_date <= today + timedelta(days=days):
            rows.append({
                "vehicle": v.to_dict(), "last_service_type": latest.service_type,
                "next_service_date": latest.next_service_date.isoformat(),
                "days_until_due": (latest.next_service_date - today).days,
                "overdue": latest.next_service_date < today,
            })
    rows.sort(key=lambda r: r["days_until_due"])
    return jsonify(rows)
