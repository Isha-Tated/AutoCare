from datetime import date

from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates

from app.models.service import SEVERITIES, DTC_STATUSES
from app.models.vehicle import VEHICLE_STATUSES


class RegisterSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=8, max=128))


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True)


class VehicleSchema(Schema):
    vin = fields.Str(required=True, validate=validate.Regexp(r"^[A-HJ-NPR-Z0-9]{17}$",
                     error="VIN must be 17 characters (no I, O or Q)."))
    registration_number = fields.Str(required=True, validate=validate.Length(min=1, max=20))
    make = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    model = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    year = fields.Int(required=True, validate=validate.Range(min=1950, max=date.today().year + 1))
    mileage = fields.Int(load_default=0, validate=validate.Range(min=0))
    status = fields.Str(load_default="active", validate=validate.OneOf(VEHICLE_STATUSES))

    @pre_load
    def normalise(self, data, **kwargs):
        data = dict(data)
        for key in ("vin", "registration_number"):
            if isinstance(data.get(key), str):
                data[key] = data[key].strip().upper()
        return data


class ServiceSchema(Schema):
    service_type = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    description = fields.Str(load_default="")
    service_date = fields.Date(required=True)
    mileage = fields.Int(load_default=None, validate=validate.Range(min=0))
    cost = fields.Decimal(load_default=0, validate=validate.Range(min=0), as_string=False)
    next_service_date = fields.Date(load_default=None)

    @validates("service_date")
    def not_future(self, value, **kwargs):
        if value > date.today():
            raise ValidationError("service_date cannot be in the future.")


class DiagnosticSchema(Schema):
    code = fields.Str(required=True, validate=validate.Regexp(
        r"^[PBCU][0-9A-F]{4}$", error="DTC must look like P0301 (letter P/B/C/U + 4 hex digits)."))
    description = fields.Str(load_default="", validate=validate.Length(max=255))
    severity = fields.Str(load_default="medium", validate=validate.OneOf(SEVERITIES))
    status = fields.Str(load_default="open", validate=validate.OneOf(DTC_STATUSES))

    @pre_load
    def normalise(self, data, **kwargs):
        data = dict(data)
        if isinstance(data.get("code"), str):
            data["code"] = data["code"].strip().upper()
        return data
