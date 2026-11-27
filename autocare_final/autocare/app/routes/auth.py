from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app.extensions import db
from app.models import User
from app.schemas import LoginSchema, RegisterSchema
from app.utils import ApiError

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    data = RegisterSchema().load(request.get_json(silent=True) or {})
    email = data["email"].lower()
    if User.query.filter_by(email=email).first():
        raise ApiError("Email already registered.", 409)
    user = User(name=data["name"], email=email)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@bp.post("/login")
def login():
    data = LoginSchema().load(request.get_json(silent=True) or {})
    user = User.query.filter_by(email=data["email"].lower()).first()
    if not user or not user.check_password(data["password"]):
        raise ApiError("Invalid email or password.", 401)
    return jsonify(access_token=create_access_token(identity=str(user.id)))


@bp.get("/me")
@jwt_required()
def me():
    return jsonify(db.session.get(User, int(get_jwt_identity())).to_dict())
