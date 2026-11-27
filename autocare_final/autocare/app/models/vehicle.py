from datetime import datetime, timezone

from app.extensions import db

VEHICLE_STATUSES = ("active", "in_service", "retired")


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    vin = db.Column(db.String(17), unique=True, nullable=False)
    registration_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    make = db.Column(db.String(50), nullable=False)
    model = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    mileage = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    owner = db.relationship("User", back_populates="vehicles")
    services = db.relationship("ServiceRecord", back_populates="vehicle",
                               cascade="all, delete-orphan", order_by="ServiceRecord.service_date.desc()")
    diagnostics = db.relationship("DiagnosticCode", back_populates="vehicle",
                                  cascade="all, delete-orphan", order_by="DiagnosticCode.recorded_at.desc()")

    def to_dict(self):
        return {
            "id": self.id, "vin": self.vin, "registration_number": self.registration_number,
            "make": self.make, "model": self.model, "year": self.year,
            "mileage": self.mileage, "status": self.status,
        }
