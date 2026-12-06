from flask import jsonify


def _response_with_headers(payload, status_code, headers=None):
    response = jsonify(payload)
    response.status_code = status_code
    if headers:
        response.headers.update(headers)
    return response

def success_response(
    data=None,
    message="Request successful",
    code="SUCCESS",
    status_code=200,
    meta=None,
    headers=None,
):
    response = _response_with_headers({
        "success": True,
        "code": code,
        "message": message,
        "data": data,
        "errors": None,
        "meta": meta
    }, status_code, headers)
    return response, status_code

def error_response(
    message="Request failed",
    code="ERROR",
    status_code=400,
    errors=None,
    headers=None,
):
    response = _response_with_headers({
        "success": False,
        "code": code,
        "message": message,
        "data": None,
        "errors": errors,
        "meta": None
    }, status_code, headers)
    return response, status_code
