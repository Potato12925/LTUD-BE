from flask import Blueprint, request

from app.controllers.user_controller import UserController
from app.utils.response import error_response

user_bp = Blueprint("users", __name__)


@user_bp.route("/users", methods=["GET"])
def list_users():
    """List guest profiles with bounded pagination; registered accounts are excluded.
    ---
    tags: [Users]
    parameters:
      - {name: page, in: query, type: integer, required: false, default: 1, minimum: 1}
      - {name: limit, in: query, type: integer, required: false, default: 20, minimum: 1, maximum: 100}
    responses:
      200:
        description: Paginated users
        schema: {$ref: '#/definitions/Envelope'}
    """
    try:
        page = _query_int("page", 1, 1)
        limit = _query_int("limit", 20, 1, 100)
    except ValueError as exc:
        return error_response("Invalid pagination parameters", "VALIDATION_ERROR", 422,
                              {"query": [str(exc)]})
    return UserController.list_users(page, limit)


@user_bp.route("/users", methods=["POST"])
def create_user():
    """Create a guest profile. id is supplied by the client.
    ---
    tags: [Users]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [id, full_name]
          properties:
            id: {type: string}
            full_name: {type: string}
            avatar_url: {type: string, x-nullable: true}
            university: {type: string, x-nullable: true}
            major: {type: string, x-nullable: true}
    responses:
      201: {description: Created, schema: {$ref: '#/definitions/Envelope'}}
      409: {description: ID conflict, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: Validation error, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "BAD_REQUEST", 400)
    return UserController.create(payload)


@user_bp.route("/users/<string:user_id>", methods=["GET"])
def get_user(user_id):
    """Get a user by ID; registered accounts require the owner's access JWT.
    ---
    tags: [Users]
    parameters: [{name: user_id, in: path, type: string, required: true}]
    responses:
      200: {description: User, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: Not found, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Registered account requires authentication, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Registered account belongs to another user, schema: {$ref: '#/definitions/Envelope'}}
    """
    return UserController.get(user_id)


@user_bp.route("/users/<string:user_id>", methods=["PATCH"])
def update_user(user_id):
    """Update writable profile fields; registered accounts require the owner's access JWT.
    ---
    tags: [Users]
    consumes: [application/json]
    parameters:
      - {name: user_id, in: path, type: string, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            full_name: {type: string}
            avatar_url: {type: string, x-nullable: true}
            university: {type: string, x-nullable: true}
            major: {type: string, x-nullable: true}
    responses:
      200: {description: Updated, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: Not found, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: Validation error, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Registered account requires authentication, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Registered account belongs to another user, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "BAD_REQUEST", 400)
    return UserController.update(user_id, payload)


@user_bp.route("/users/<string:user_id>", methods=["DELETE"])
def delete_user(user_id):
    """Delete a user profile; registered accounts require the owner's access JWT.
    ---
    tags: [Users]
    parameters: [{name: user_id, in: path, type: string, required: true}]
    responses:
      200: {description: Deleted, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: Not found, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Registered account requires authentication, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Registered account belongs to another user, schema: {$ref: '#/definitions/Envelope'}}
    """
    return UserController.delete(user_id)


def _query_int(name, default, minimum, maximum=None):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if value < minimum or (maximum is not None and value > maximum):
        bound = f"between {minimum} and {maximum}" if maximum else f"at least {minimum}"
        raise ValueError(f"{name} must be {bound}")
    return value
