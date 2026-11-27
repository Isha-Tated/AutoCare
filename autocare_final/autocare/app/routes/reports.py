from datetime import date

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from app.extensions import db
from app.models import DiagnosticCode, ServiceRecord, Vehicle
from app.utils import current_user_id, get_owned_vehicle

bp = Blueprint("reports", __name__, url_prefix="/api/reports")

SEVERITY_PENALTY = {"low": 5, "medium": 10, "high": 20, "critical": 35}
OVERDUE_PENALTY = 15


def health_for(vehicle):
    """Simple explainable score: 100 minus penalties for open DTCs and overdue service."""
    score, factors = 100, []
    for d in vehicle.diagnostics:
        if d.status == "open":
            score -= SEVERITY_PENALTY[d.severity]
            factors.append(f"Open {d.severity} DTC {d.code}")
    latest = next((s for s in vehicle.services if s.next_service_date), None)
    if latest and latest.next_service_date < date.today():
        score -= OVERDUE_PENALTY
        factors.append(f"Service overdue since {latest.next_service_date.isoformat()}")
    score = max(score, 0)
    rating = "good" if score >= 80 else "fair" if score >= 50 else "poor"
    return {"score": score, "rating": rating, "factors": factors}


@bp.get("/summary")
@jwt_required()
def summary():
    uid = current_user_id()
    vehicles = Vehicle.query.filter_by(owner_id=uid).all()
    by_status = dict(db.session.query(Vehicle.status, func.count()).filter_by(owner_id=uid)
                     .group_by(Vehicle.status).all())
    svc = (db.session.query(func.count(ServiceRecord.id), func.coalesce(func.sum(ServiceRecord.cost), 0))
           .join(Vehicle).filter(Vehicle.owner_id == uid).one())
    sev = dict(db.session.query(DiagnosticCode.severity, func.count()).join(Vehicle)
               .filter(Vehicle.owner_id == uid, DiagnosticCode.status == "open")
               .group_by(DiagnosticCode.severity).all())
    scores = [health_for(v)["score"] for v in vehicles]
    return jsonify({
        "total_vehicles": len(vehicles), "vehicles_by_status": by_status,
        "total_services": svc[0], "total_service_cost": float(svc[1]),
        "open_dtcs_by_severity": sev,
        "average_health_score": round(sum(scores) / len(scores), 1) if scores else None,
    })


@bp.get("/vehicles/<int:vehicle_id>/health")
@jwt_required()
def vehicle_health(vehicle_id):
    v = get_owned_vehicle(vehicle_id)
    cost = sum(float(s.cost or 0) for s in v.services)
    return jsonify({
        "vehicle": v.to_dict(), "health": health_for(v),
        "service_count": len(v.services), "total_service_cost": cost,
        "last_service": v.services[0].to_dict() if v.services else None,
        "open_dtcs": [d.to_dict() for d in v.diagnostics if d.status == "open"],
    })
