import json
from pathlib import Path
from flask import current_app, request
from marshmallow import ValidationError

from app.schemas.ai_schema import (
    ExistingNodeSchema,
    ExtractGraphRequestSchema,
    LayoutGraphRequestSchema,
)
from app.services.ai_service import AiService, AiServiceError
from app.utils.response import error_response, success_response


class AiController:
    @staticmethod
    def extract_graph(payload):
        try:
            values = ExtractGraphRequestSchema().load(payload)
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)

        try:
            data = AiService.extract_graph(current_app.config, values)
        except AiServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)

        return success_response(
            data=data,
            message="Knowledge graph extracted successfully",
            code="SUCCESS",
            status_code=200,
        )

    @staticmethod
    def extract_graph_pdf():
        uploaded = request.files.get("file")
        if uploaded is None:
            return error_response(
                "Request validation failed",
                "VALIDATION_ERROR",
                422,
                {"file": ["PDF file is required"]},
            )

        subject_name = (request.form.get("subject_name") or "").strip()
        if not subject_name:
            return error_response(
                "Request validation failed",
                "VALIDATION_ERROR",
                422,
                {"subject_name": ["subject_name is required"]},
            )

        document_title = (
            request.form.get("document_title")
            or Path(uploaded.filename or "document.pdf").stem
            or "document"
        ).strip()

        existing_nodes_json = None
        raw_existing = request.form.get("existing_nodes")
        if raw_existing:
            try:
                parsed = json.loads(raw_existing)
                if not isinstance(parsed, list):
                    raise ValueError("existing_nodes must be a JSON array")
                validated_nodes = ExistingNodeSchema(many=True).load(parsed)
                existing_nodes_json = json.dumps(validated_nodes)
            except (ValueError, ValidationError):
                return error_response(
                    "Request validation failed",
                    "VALIDATION_ERROR",
                    422,
                    {"existing_nodes": ["Invalid existing_nodes JSON array"]},
                )

        pdf_bytes = uploaded.read()
        try:
            data = AiService.extract_graph_pdf(
                current_app.config,
                pdf_bytes=pdf_bytes,
                filename=uploaded.filename or "document.pdf",
                subject_name=subject_name,
                document_title=document_title,
                existing_nodes_json=existing_nodes_json,
            )
        except AiServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)

        return success_response(
            data=data,
            message="PDF knowledge graph extracted successfully",
            code="SUCCESS",
            status_code=200,
        )

    @staticmethod
    def layout_graph(payload):
        try:
            values = LayoutGraphRequestSchema().load(payload)
        except ValidationError as exc:
            return error_response("Request validation failed", "VALIDATION_ERROR", 422, exc.messages)

        try:
            data = AiService.layout_graph(current_app.config, values)
        except AiServiceError as exc:
            return error_response(str(exc), code=exc.code, status_code=exc.status_code, errors=exc.errors)

        return success_response(
            data=data,
            message="Knowledge graph layout computed successfully",
            code="SUCCESS",
            status_code=200,
        )
