from flask import Blueprint
from flask_jwt_extended import jwt_required
from app.controllers.auth_controller import AuthController

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/auth/register")
def register():
    """Request a registration OTP.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [full_name, email, password]
          properties:
            full_name: {type: string}
            email: {type: string, format: email}
            password: {type: string, minLength: 15, maxLength: 128}
    responses:
      202: {description: OTP_SENT, schema: {$ref: '#/definitions/Envelope'}}
      409: {description: EMAIL_ALREADY_EXISTS, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
      503: {description: EMAIL_SERVICE_UNAVAILABLE, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.register()


@auth_bp.post("/auth/register/verify")
def register_verify():
    """Verify registration code and create account.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema: {$ref: '#/definitions/OtpVerification'}
    responses:
      201: {description: REGISTER_SUCCESS, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: OTP_INVALID or OTP_EXPIRED, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: OTP_ATTEMPTS_EXCEEDED or RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.register_verify()


@auth_bp.post("/auth/otp/resend")
def resend():
    """Resend an OTP; replace the previous challenge ID.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema: {$ref: '#/definitions/ChallengeRequest'}
    responses:
      202: {description: OTP_SENT, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: OTP_INVALID or OTP_EXPIRED, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.resend()


@auth_bp.post("/auth/login")
def login():
    """Login to a verified local account.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [email, password]
          properties:
            email: {type: string, format: email}
            password: {type: string}
    responses:
      200: {description: LOGIN_SUCCESS, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: INVALID_CREDENTIALS, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.login()


@auth_bp.post("/auth/password/forgot")
def forgot():
    """Request a recovery code; response does not disclose account existence.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [email]
          properties:
            email: {type: string, format: email}
    responses:
      202: {description: PASSWORD_RESET_REQUESTED, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.forgot()


@auth_bp.post("/auth/password/verify")
def password_verify():
    """Exchange a recovery OTP for a one-time reset token.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema: {$ref: '#/definitions/OtpVerification'}
    responses:
      200: {description: OTP_VERIFIED, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: OTP_INVALID or OTP_EXPIRED, schema: {$ref: '#/definitions/Envelope'}}
      429: {description: OTP_ATTEMPTS_EXCEEDED or RATE_LIMITED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.password_verify()


@auth_bp.post("/auth/password/reset")
def reset():
    """Change password using a one-time reset token.
    ---
    tags: [Auth]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [reset_token, new_password]
          properties:
            reset_token: {type: string}
            new_password: {type: string, minLength: 15, maxLength: 128}
    responses:
      200: {description: PASSWORD_RESET_SUCCESS, schema: {$ref: '#/definitions/Envelope'}}
      400: {description: RESET_TOKEN_INVALID, schema: {$ref: '#/definitions/Envelope'}}
      422: {description: VALIDATION_ERROR, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.reset()


@auth_bp.post("/auth/refresh")
@jwt_required(refresh=True)
def refresh():
    """Rotate a refresh token.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    responses:
      200: {description: TOKEN_REFRESHED, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: TOKEN_REVOKED or UNAUTHORIZED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.refresh()


@auth_bp.post("/auth/logout")
@jwt_required()
def logout():
    """Revoke the current session family.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    responses:
      200: {description: LOGOUT_SUCCESS, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: UNAUTHORIZED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.logout()


@auth_bp.get("/auth/me")
@jwt_required()
def me():
    """Get the current safe user profile.
    ---
    tags: [Auth]
    security: [{Bearer: []}]
    responses:
      200: {description: SUCCESS, schema: {$ref: '#/definitions/Envelope'}}
      401: {description: TOKEN_REVOKED or UNAUTHORIZED, schema: {$ref: '#/definitions/Envelope'}}
    """
    return AuthController.me()
