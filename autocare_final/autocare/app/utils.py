from flask import request
from flask_jwt_extended import get_jwt_identity

from app.models import Vehicle


class ApiError(Exception):
    def __init__(self, message, status=400, details=None):
        self.message, self.status, self.details = message, status, details


def current_user_id():
    return int(get_jwt_identity())


def get_owned_vehicle(vehicle_id):
    """Fetch a vehicle only if it belongs to the logged-in user (404 otherwise)."""
    v = Vehicle.query.filter_by(id=vehicle_id, owner_id=current_user_id()).first()
    if v is None:
        raise ApiError("Vehicle not found.", 404)
    return v


def paginate(query, serializer=lambda x: x.to_dict()):
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 10, type=int), 1), 100)
    p = query.paginate(page=page, per_page=per_page, error_out=False)
    return {"items": [serializer(i) for i in p.items],
            "page": p.page, "per_page": per_page, "total": p.total, "pages": p.pages}
