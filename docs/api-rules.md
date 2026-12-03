# REST API and Swagger Rules

## Contracts

- Use Flask Blueprints and the existing `/api/v1` prefix; avoid duplicating the prefix within routes.
- Use resource-oriented paths and appropriate HTTP verbs for new endpoints.
- Keep JSON property names consistent with existing contracts; use snake_case for new fields unless a contract requires otherwise.
- Preserve existing response shapes, especially the health endpoint (`status`, `message`, `version`).
- Do not introduce a global response envelope or breaking contract without explicit agreement.
- For new errors, prefer a consistent JSON structure containing a safe message and stable machine-readable code, following existing conventions if present.
- Use 200 for successful reads/updates, 201 for creation, 204 for successful empty responses, 400 for malformed input, 401 for missing/invalid authentication, 403 for forbidden access, 404 for missing resources, 409 for conflicts, and 422 for semantic validation if consistent with the API contract.
- Never return a body with 204. Never expose stack traces in API responses.

## Validation and serialization

- Validate body, path and query parameters at the HTTP boundary; use existing schemas or Marshmallow where appropriate.
- Reject malformed JSON and invalid input predictably; define required, optional and nullable fields explicitly.
- Do not trust client-provided ownership, roles or server-controlled fields.
- Serialize responses explicitly; never dump ORM internals or password hashes.
- For collection endpoints, introduce bounded pagination when needed and document ordering, filters and limits.
- Use ISO 8601 timestamps with explicit timezone for new timestamp contracts.

## Swagger / Flasgger

- Document every new public endpoint using Flasgger-compatible docstring YAML or the existing documentation mechanism.
- Match the configured specification version; the baseline uses Swagger 2-style `responses.schema`, not OpenAPI 3 syntax.
- Include tags, summary, parameters, request body where applicable, security requirements, response schemas, relevant error codes and safe examples.
- For Swagger 2 JSON requests use `in: body` with a schema; document path/query parameters separately.
- Document Bearer authentication with a Swagger 2 `apiKey` security definition in the Authorization header when JWT-protected endpoints are added. Apply security only to protected operations or override global security for public endpoints.
- Keep example credentials fake; never use real tokens or personal data.
- Verify the generated spec (baseline `/apispec_1.json`) and Swagger UI (`/apidocs/`) when available.
- Do not treat Swagger metadata as runtime validation unless validation is explicitly configured and tested.

## Android interoperability

- Maintain predictable JSON types, nullability, status codes and content types for Retrofit/OkHttp clients.
- Keep URLs configurable on clients; never hard-code LAN IPs into server business logic.
- Android Emulator commonly reaches the development host via `10.0.2.2`; physical devices require a reachable host address.
- Use HTTPS in production. Any cleartext exception must be development-only.
- CORS is a browser concern; do not enable permissive CORS solely for native Android networking.
