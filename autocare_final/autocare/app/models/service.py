from datetime import datetime, timezone

from app.extensions import db

SEVERITIES = ("low", "medium", "high", "critical")
DTC_STATUSES = ("open", "resolved")


class ServiceRecord(db.Model):
    __tablename__ = "service_records"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False, index=True)
    service_type = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    service_date = db.Column(db.Date, nullable=False)
    mileage = db.Column(db.Integer)
    cost = db.Column(db.Numeric(10, 2), default=0)
    next_service_date = db.Column(db.Date, index=True)

    vehicle = db.relationship("Vehicle", back_populates="services")

    def to_dict(self):
        return {
            "id": self.id, "vehicle_id": self.vehicle_id, "service_type": self.service_type,
            "description": self.description, "service_date": self.service_date.isoformat(),
            "mileage": self.mileage, "cost": float(self.cost or 0),
            "next_service_date": self.next_service_date.isoformat() if self.next_service_date else None,
        }


class DiagnosticCode(db.Model):
    __tablename__ = "diagnostic_codes"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False, index=True)
    code = db.Column(db.String(10), nullable=False, index=True)  # e.g. P0301
    description = db.Column(db.String(255), default="")
    severity = db.Column(db.String(10), default="medium", nullable=False)
    status = db.Column(db.String(10), default="open", nullable=False, index=True)
    recorded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = db.Column(db.DateTime)

    vehicle = db.relationship("Vehicle", back_populates="diagnostics")

    def to_dict(self):
        return {
            "id": self.id, "vehicle_id": self.vehicle_id, "code": self.code,
            "description": self.description, "severity": self.severity, "status": self.status,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }
