from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import DiagnosticCode, Vehicle
from app.schemas import DiagnosticSchema
from app.utils import ApiError, current_user_id, get_owned_vehicle, paginate

bp = Blueprint("diagnostics", __name__, url_prefix="/api")


@bp.post("/vehicles/<int:vehicle_id>/diagnostics")
@jwt_required()
def add_dtc(vehicle_id):
    v = get_owned_vehicle(vehicle_id)
    data = DiagnosticSchema().load(request.get_json(silent=True) or {})
    data["code"] = data["code"].upper()
    dtc = DiagnosticCode(vehicle_id=v.id, **data)
    db.session.add(dtc)
    db.session.commit()
    return jsonify(dtc.to_dict()), 201


@bp.get("/vehicles/<int:vehicle_id>/diagnostics")
@jwt_required()
def list_dtcs(vehicle_id):
    get_owned_vehicle(vehicle_id)
    q = DiagnosticCode.query.filter_by(vehicle_id=vehicle_id)
    for field in ("status", "severity"):
        if request.args.get(field):
            q = q.filter(getattr(DiagnosticCode, field) == request.args[field])
    return jsonify(paginate(q.order_by(DiagnosticCode.recorded_at.desc())))


@bp.get("/diagnostics")
@jwt_required()
def list_all_dtcs():
    """All DTCs across the user's fleet. Filters: ?status=, ?severity=, ?code=, ?vehicle_id="""
    q = (DiagnosticCode.query.join(Vehicle).filter(Vehicle.owner_id == current_user_id()))
    a = request.args
    if a.get("status"):
        q = q.filter(DiagnosticCode.status == a["status"])
    if a.get("severity"):
        q = q.filter(DiagnosticCode.severity == a["severity"])
    if a.get("code"):
        q = q.filter(DiagnosticCode.code == a["code"].upper())
    if a.get("vehicle_id", type=int):
        q = q.filter(DiagnosticCode.vehicle_id == a.get("vehicle_id", type=int))
    return jsonify(paginate(q.order_by(DiagnosticCode.recorded_at.desc())))


@bp.patch("/diagnostics/<int:dtc_id>/resolve")
@jwt_required()
def resolve_dtc(dtc_id):
    dtc = (DiagnosticCode.query.join(Vehicle)
           .filter(DiagnosticCode.id == dtc_id, Vehicle.owner_id == current_user_id()).first())
    if dtc is None:
        raise ApiError("Diagnostic code not found.", 404)
    dtc.status, dtc.resolved_at = "resolved", datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(dtc.to_dict())
