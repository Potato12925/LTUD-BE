import re
from marshmallow import RAISE, Schema, ValidationError, fields, validates


def password_policy(value):
    if not isinstance(value, str) or not 8 <= len(value) <= 128 or len(value.encode("utf-8")) > 1024:
        raise ValidationError("Password must be 8-128 characters and at most 1024 UTF-8 bytes")


class StrictSchema(Schema):
    class Meta:
        unknown = RAISE


class RegisterSchema(StrictSchema):
    full_name = fields.String(required=True)
    email = fields.Email(required=True)
    password = fields.String(required=True)
    university = fields.String(allow_none=True, load_default=None)
    major = fields.String(allow_none=True, load_default=None)

    @validates("full_name")
    def validate_name(self, value, **kwargs):
        if not value.strip() or len(value) > 255:
            raise ValidationError("Name must contain 1-255 characters")

    @validates("password")
    def validate_password(self, value, **kwargs):
        password_policy(value)

    @validates("university")
    def validate_university(self, value, **kwargs):
        if value is not None and len(value.strip()) > 255:
            raise ValidationError("University must be at most 255 characters")

    @validates("major")
    def validate_major(self, value, **kwargs):
        if value is not None and len(value.strip()) > 255:
            raise ValidationError("Major must be at most 255 characters")

    def load(self, data, *, many=None, partial=None, unknown=None):
        result = super().load(data, many=many, partial=partial, unknown=unknown)
        for key in ("university", "major"):
            result[key] = (result[key].strip() or None) if result[key] is not None else None
        return result


class EmailSchema(StrictSchema):
    email = fields.Email(required=True)


class LoginSchema(EmailSchema):
    password = fields.String(required=True)


class ChallengeSchema(StrictSchema):
    challenge_id = fields.String(required=True)


class VerifySchema(ChallengeSchema):
    otp = fields.String(required=True)

    @validates("otp")
    def validate_otp(self, value, **kwargs):
        if not re.fullmatch(r"[0-9]{6}", value):
            raise ValidationError("OTP must be exactly six ASCII digits")


class ResetSchema(StrictSchema):
    reset_token = fields.String(required=True)
    new_password = fields.String(required=True)

    @validates("new_password")
    def validate_password(self, value, **kwargs):
        password_policy(value)


def normalize_email(data):
    if "email" in data:
        data["email"] = data["email"].strip().lower()
        if len(data["email"]) > 320:
            raise ValidationError({"email": ["Email is too long"]})
    return data
