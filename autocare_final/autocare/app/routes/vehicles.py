from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import or_

from app.extensions import db
from app.models import Vehicle
from app.schemas import VehicleSchema
from app.utils import ApiError, current_user_id, get_owned_vehicle, paginate

bp = Blueprint("vehicles", __name__, url_prefix="/api/vehicles")


def _check_unique(data, exclude_id=None):
    for field in ("vin", "registration_number"):
        if field in data:
            q = Vehicle.query.filter(getattr(Vehicle, field) == data[field])
            if exclude_id:
                q = q.filter(Vehicle.id != exclude_id)
            if q.first():
                raise ApiError(f"A vehicle with this {field} already exists.", 409)


@bp.post("")
@jwt_required()
def create_vehicle():
    data = VehicleSchema().load(request.get_json(silent=True) or {})
    data["vin"] = data["vin"].upper()
    data["registration_number"] = data["registration_number"].upper()
    _check_unique(data)
    v = Vehicle(owner_id=current_user_id(), **data)
    db.session.add(v)
    db.session.commit()
    return jsonify(v.to_dict()), 201


@bp.get("")
@jwt_required()
def list_vehicles():
    """Filters: ?status=, ?make=, ?registration_number=, ?q= (free-text search)."""
    q = Vehicle.query.filter_by(owner_id=current_user_id())
    a = request.args
    if a.get("status"):
        q = q.filter(Vehicle.status == a["status"])
    if a.get("make"):
        q = q.filter(Vehicle.make.ilike(a["make"]))
    if a.get("registration_number"):
        q = q.filter(Vehicle.registration_number == a["registration_number"].upper())
    if a.get("q"):
        like = f"%{a['q']}%"
        q = q.filter(or_(Vehicle.make.ilike(like), Vehicle.model.ilike(like),
                         Vehicle.registration_number.ilike(like), Vehicle.vin.ilike(like)))
    return jsonify(paginate(q.order_by(Vehicle.id)))


@bp.get("/<int:vehicle_id>")
@jwt_required()
def get_vehicle(vehicle_id):
    return jsonify(get_owned_vehicle(vehicle_id).to_dict())


@bp.put("/<int:vehicle_id>")
@bp.patch("/<int:vehicle_id>")
@jwt_required()
def update_vehicle(vehicle_id):
    v = get_owned_vehicle(vehicle_id)
    partial = request.method == "PATCH"
    data = VehicleSchema(partial=partial).load(request.get_json(silent=True) or {})
    if "vin" in data:
        data["vin"] = data["vin"].upper()
    if "registration_number" in data:
        data["registration_number"] = data["registration_number"].upper()
    _check_unique(data, exclude_id=v.id)
    for k, val in data.items():
        setattr(v, k, val)
    db.session.commit()
    return jsonify(v.to_dict())


@bp.delete("/<int:vehicle_id>")
@jwt_required()
def delete_vehicle(vehicle_id):
    db.session.delete(get_owned_vehicle(vehicle_id))
    db.session.commit()
    return "", 204
