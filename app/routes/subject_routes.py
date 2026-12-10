from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.controllers.subject_controller import SubjectController
from app.utils.response import error_response

subject_bp = Blueprint("subjects", __name__)


@subject_bp.get("/subjects")
@jwt_required()
def list_subjects():
    """List subjects owned by the authenticated user.
    ---
    tags: [Subjects]
    security: [{Bearer: []}]
    parameters:
      - {name: page, in: query, type: integer, required: false, default: 1, minimum: 1}
      - {name: limit, in: query, type: integer, required: false, default: 20, minimum: 1, maximum: 100}
      - {name: search, in: query, type: string, required: false, description: Case-insensitive name or code filter}
    responses:
      200: {description: Paginated subjects, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: Invalid pagination parameters, schema: {$ref: '#/definitions/Envelope'}}
    """
    try:
        page = _query_int("page", 1, 1)
        limit = _query_int("limit", 20, 1, 100)
    except ValueError as exc:
        return error_response("Invalid pagination parameters", "VALIDATION_ERROR", 422, {"query": [str(exc)]})
    search = request.args.get("search")
    return SubjectController.list_subjects(get_jwt_identity(), page, limit, search)


@subject_bp.post("/subjects")
@jwt_required()
def create_subject():
    """Create a subject owned by the authenticated user.
    ---
    tags: [Subjects]
    security: [{Bearer: []}]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [name]
          additionalProperties: false
          properties:
            name: {type: string, minLength: 1, maxLength: 200}
            code: {type: string, maxLength: 50, x-nullable: true}
            description: {type: string, maxLength: 1000, x-nullable: true}
            color_hex: {type: string, default: "#4F46E5", pattern: "^#[0-9A-Fa-f]{6}$"}
    responses:
      201: {description: Subject created, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: Invalid JSON body, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "INVALID_REQUEST", 400)
    return SubjectController.create(get_jwt_identity(), payload)


@subject_bp.get("/subjects/<int:subject_id>")
@jwt_required()
def get_subject(subject_id):
    """Get a single subject owned by the authenticated user.
    ---
    tags: [Subjects]
    security: [{Bearer: []}]
    parameters:
      - {name: subject_id, in: path, type: integer, required: true}
    responses:
      200: {description: Subject details, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Forbidden, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: SUBJECT_NOT_FOUND, schema: {$ref: '#/definitions/Envelope'}}
    """
    return SubjectController.get(subject_id, get_jwt_identity())


@subject_bp.patch("/subjects/<int:subject_id>")
@jwt_required()
def update_subject(subject_id):
    """Update writable fields of a subject owned by the authenticated user.
    ---
    tags: [Subjects]
    security: [{Bearer: []}]
    consumes: [application/json]
    parameters:
      - {name: subject_id, in: path, type: integer, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          additionalProperties: false
          properties:
            name: {type: string, minLength: 1, maxLength: 200}
            code: {type: string, maxLength: 50, x-nullable: true}
            description: {type: string, maxLength: 1000, x-nullable: true}
            color_hex: {type: string, pattern: "^#[0-9A-Fa-f]{6}$"}
    responses:
      200: {description: Subject updated, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: Invalid JSON body, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Forbidden, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: SUBJECT_NOT_FOUND, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "INVALID_REQUEST", 400)
    return SubjectController.update(subject_id, get_jwt_identity(), payload)


@subject_bp.delete("/subjects/<int:subject_id>")
@jwt_required()
def delete_subject(subject_id):
    """Delete a subject owned by the authenticated user.
    ---
    tags: [Subjects]
    security: [{Bearer: []}]
    parameters:
      - {name: subject_id, in: path, type: integer, required: true}
    responses:
      200: {description: Subject deleted, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      403: {description: Forbidden, schema: {$ref: '#/definitions/Envelope'}}
      404: {description: SUBJECT_NOT_FOUND, schema: {$ref: '#/definitions/Envelope'}}
    """
    return SubjectController.delete(subject_id, get_jwt_identity())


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
