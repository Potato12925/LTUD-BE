from marshmallow import RAISE, Schema, fields, validate


class UserCreateSchema(Schema):
    class Meta:
        unknown = RAISE

    id = fields.String(required=True, validate=validate.Length(min=1, max=255))
    full_name = fields.String(required=True, validate=validate.Length(min=1, max=255))
    email = fields.Email(allow_none=True, load_default=None)
    avatar_url = fields.String(allow_none=True, load_default=None)
    university = fields.String(allow_none=True, load_default=None)
    major = fields.String(allow_none=True, load_default=None)
    auth_provider = fields.String(load_default="GUEST", validate=validate.Length(min=1, max=100))


class UserUpdateSchema(Schema):
    class Meta:
        unknown = RAISE

    full_name = fields.String(validate=validate.Length(min=1, max=255))
    email = fields.Email(allow_none=True)
    avatar_url = fields.String(allow_none=True)
    university = fields.String(allow_none=True)
    major = fields.String(allow_none=True)


def serialize_user(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "avatar_url": user.avatar_url,
        "university": user.university,
        "major": user.major,
        "auth_provider": user.auth_provider,
        "created_at": user.created_at,
    }
