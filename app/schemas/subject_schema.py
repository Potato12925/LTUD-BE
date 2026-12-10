from marshmallow import RAISE, Schema, ValidationError, fields, pre_load, validate

HEX_COLOR_REGEX = r"^#[0-9A-Fa-f]{6}$"


def _strip_optional(value):
    if value is None:
        return None
    if isinstance(value, str):
        trimmed = value.strip()
        return trimmed if trimmed else None
    return value


class SubjectCreateSchema(Schema):
    class Meta:
        unknown = RAISE

    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    code = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=50))
    description = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=1000))
    color_hex = fields.String(
        load_default="#4F46E5",
        validate=validate.Regexp(HEX_COLOR_REGEX, error="Must be a valid 6-digit hex color like #4F46E5"),
    )

    @pre_load
    def normalize_fields(self, data, **_kwargs):
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        if isinstance(cleaned.get("name"), str):
            cleaned["name"] = cleaned["name"].strip()
        if "code" in cleaned:
            cleaned["code"] = _strip_optional(cleaned["code"])
        if "description" in cleaned:
            cleaned["description"] = _strip_optional(cleaned["description"])
        if isinstance(cleaned.get("color_hex"), str):
            cleaned["color_hex"] = cleaned["color_hex"].strip().upper()
        return cleaned


class SubjectUpdateSchema(Schema):
    class Meta:
        unknown = RAISE

    name = fields.String(validate=validate.Length(min=1, max=200))
    code = fields.String(allow_none=True, validate=validate.Length(max=50))
    description = fields.String(allow_none=True, validate=validate.Length(max=1000))
    color_hex = fields.String(
        validate=validate.Regexp(HEX_COLOR_REGEX, error="Must be a valid 6-digit hex color like #4F46E5"),
    )

    @pre_load
    def normalize_fields(self, data, **_kwargs):
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        if "name" in cleaned:
            if cleaned["name"] is None or not isinstance(cleaned["name"], str):
                raise ValidationError({"name": ["Not a valid string."]})
            cleaned["name"] = cleaned["name"].strip()
        if "code" in cleaned:
            cleaned["code"] = _strip_optional(cleaned["code"])
        if "description" in cleaned:
            cleaned["description"] = _strip_optional(cleaned["description"])
        if "color_hex" in cleaned:
            if cleaned["color_hex"] is None or not isinstance(cleaned["color_hex"], str):
                raise ValidationError({"color_hex": ["Not a valid string."]})
            cleaned["color_hex"] = cleaned["color_hex"].strip().upper()
        return cleaned


def serialize_subject(subject) -> dict:
    return {
        "id": subject.id,
        "user_id": subject.user_id,
        "name": subject.name,
        "code": subject.code,
        "description": subject.description,
        "color_hex": subject.color_hex,
        "coverage_percent": subject.coverage_percent,
        "created_at": subject.created_at,
        "updated_at": subject.updated_at,
    }
