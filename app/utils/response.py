from flask import jsonify

def success_response(
    data=None,
    message="Request successful",
    code="SUCCESS",
    status_code=200,
    meta=None
):
    return jsonify({
        "success": True,
        "code": code,
        "message": message,
        "data": data,
        "errors": None,
        "meta": meta
    }), status_code

def error_response(
    message="Request failed",
    code="ERROR",
    status_code=400,
    errors=None
):
    return jsonify({
        "success": False,
        "code": code,
        "message": message,
        "data": None,
        "errors": errors,
        "meta": None
    }), status_code 