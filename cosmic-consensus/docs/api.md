# API

Every `/api/*` route requires `Authorization: Bearer <Cognito access token>`. POST, PUT and DELETE must come from the app's own origin. Errors look like `{"error": "...", "detail": ...}`.

```yaml
openapi: 3.1.0
info: { title: Cosmic Consensus API, version: 1.0.0 }
security: [{ cognito: [] }]
components:
  securitySchemes:
    cognito: { type: http, scheme: bearer, bearerFormat: JWT }
  schemas:
    Profile:
      type: object
      required: [birth_date, birth_time, place, lat, lon, zone, confirmed_offset_minutes]
      additionalProperties: false
      properties:
        birth_date: { type: string, format: date, description: "1800-01-01 to 2399-12-31" }
        birth_time: { type: string, example: "06:30:00", description: local clock time }
        time_accuracy: { enum: [exact, approx_15m, approx_1h, unknown] }
        place: { type: string, maxLength: 120 }
        lat: { type: number, minimum: -90, maximum: 90 }
        lon: { type: number, minimum: -180, maximum: 180 }
        zone: { type: string, description: IANA time zone }
        full_name: { type: [string, "null"], maxLength: 100 }
        confirmed_offset_minutes: { type: integer, description: must equal the offset from /api/resolve-time }
paths:
  /api/resolve-time:
    post:
      summary: Preview the UTC offset for a local birth time (refuses DST gaps/overlaps with 422)
  /api/profile:
    get: { summary: Current profile (404 if none) }
    put:
      summary: Create or edit the profile; each save is a new version (5 per day)
      requestBody: { content: { application/json: { schema: { $ref: "#/components/schemas/Profile" } } } }
  /api/readings:
    post:
      summary: Generate a reading from the current profile (30 per day)
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                consensus_mode: { enum: [strict, majority], default: strict }
                horizon_months: { type: integer, minimum: 3, maximum: 36, default: 24 }
    get: { summary: "List readings: id, created_at, profile_version, per-domain prediction counts" }
  /api/readings/{id}:
    get: { summary: One full reading (charts, signals, consensus) }
  /api/export:
    get: { summary: JSON download of profile, profile history and all readings }
  /api/account:
    delete: { summary: Delete all data and the Cognito user; requires sign-in within the last 5 minutes }
```

Public routes: `/`, `/app.js`, `/app.css`, `/favicon.svg`, `/cities.json`, `/LICENSE.txt` and `/config.json` (pool id, client id and auth domain; none of these is secret).
