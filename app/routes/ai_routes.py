from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.controllers.ai_controller import AiController
from app.utils.response import error_response

ai_bp = Blueprint("ai", __name__)


@ai_bp.post("/ai/documents/extract-graph")
@jwt_required()
def extract_graph():
    """Extract a knowledge graph from a slide/document image via the AI microservice.
    ---
    tags: [AI]
    security: [{Bearer: []}]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [subject_name, document_title, image_base64]
          properties:
            subject_name: {type: string}
            document_title: {type: string}
            image_base64: {type: string}
            mime_type: {type: string, default: image/jpeg}
            existing_nodes:
              type: array
              items:
                type: object
                required: [canonical_key, title]
                properties:
                  canonical_key: {type: string}
                  title: {type: string}
    responses:
      200: {description: Knowledge graph extracted, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      413: {description: IMAGE_TOO_LARGE, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR or UNREADABLE_DOCUMENT, schema: {$ref: '#/definitions/Envelope'}}
      502: {description: AI_SERVICE_ERROR, schema: {$ref: '#/definitions/Envelope'}}
      503: {description: SERVICE_UNAVAILABLE, schema: {$ref: '#/definitions/Envelope'}}
      504: {description: AI_SERVICE_TIMEOUT, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "INVALID_REQUEST", 400)
    return AiController.extract_graph(payload)


@ai_bp.post("/ai/documents/extract-graph-pdf")
@jwt_required()
def extract_graph_pdf():
    """Extract a unified knowledge graph from a multi-page PDF via the AI microservice.
    ---
    tags: [AI]
    security: [{Bearer: []}]
    consumes: [multipart/form-data]
    parameters:
      - {name: file, in: formData, type: file, required: true, description: PDF document}
      - {name: subject_name, in: formData, type: string, required: true}
      - {name: document_title, in: formData, type: string, required: false}
      - {name: existing_nodes, in: formData, type: string, required: false, description: JSON array of existing nodes}
    responses:
      200: {description: PDF knowledge graph extracted, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      413: {description: FILE_TOO_LARGE, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR or UNREADABLE_DOCUMENT, schema: {$ref: '#/definitions/Envelope'}}
      502: {description: AI_SERVICE_ERROR, schema: {$ref: '#/definitions/Envelope'}}
      503: {description: SERVICE_UNAVAILABLE, schema: {$ref: '#/definitions/Envelope'}}
      504: {description: AI_SERVICE_TIMEOUT, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AiController.extract_graph_pdf()


@ai_bp.post("/ai/graph/layout")
@jwt_required()
def layout_graph():
    """Recompute warm-start 3D coordinates for a merged subject graph via the AI microservice.
    ---
    tags: [AI]
    security: [{Bearer: []}]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [nodes]
          properties:
            nodes:
              type: array
              items:
                type: object
                required: [canonical_key]
                properties:
                  canonical_key: {type: string}
                  pos_x: {type: number, x-nullable: true}
                  pos_y: {type: number, x-nullable: true}
                  pos_z: {type: number, x-nullable: true}
            edges:
              type: array
              items:
                type: object
                required: [source_canonical_key, target_canonical_key]
                properties:
                  source_canonical_key: {type: string}
                  target_canonical_key: {type: string}
                  relation_type: {type: string, default: PREREQUISITE}
                  weight: {type: number, default: 1.0}
    responses:
      200: {description: Layout computed, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: Missing or invalid JWT, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR, schema: {$ref: '#/definitions/Envelope'}}
      502: {description: AI_SERVICE_ERROR, schema: {$ref: '#/definitions/Envelope'}}
      503: {description: SERVICE_UNAVAILABLE, schema: {$ref: '#/definitions/Envelope'}}
      504: {description: AI_SERVICE_TIMEOUT, schema: {$ref: '#/definitions/Envelope'}}
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("A JSON object is required", "INVALID_REQUEST", 400)
    return AiController.layout_graph(payload)
