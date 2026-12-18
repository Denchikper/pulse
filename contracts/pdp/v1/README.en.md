# Pulse Device Protocol v1

[Русский](README.md) · [OpenAPI](openapi.yaml)

PDP is the controller management API. Controllers initiate HTTPS requests to report state and receive configuration and jobs. Time-series collection runs independently.

## Enrollment

The operator provisions the controller with the server address, a trusted CA and an expiring single-use enrollment token. The controller generates 32 random bytes with a cryptographically secure generator, encodes them as lowercase hex, and persists the resulting device token and the idempotency key before sending its first request.

```http
POST /api/device/v1/enrollment HTTP/1.1
Host: pulse.example.com
Authorization: Bearer example-enrollment-token
Idempotency-Key: 6cd8f77a-a6b8-4ed3-aa5d-bd413e868110
Content-Type: application/json

{"model":"WT32-ETH01","firmwareVersion":"1.0.0","deviceToken":"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}
```

The `201` response contains `deviceId`. The server atomically creates the device, binds the unique device token to it and consumes the enrollment token. An identical request within 24 hours returns the original `201` even if the consumed enrollment token has since expired. This exception applies only to the original request and an active registration. A consumed token with a new key receives `401`. Upon success, the controller persists `deviceId` and deletes the enrollment token. If the replay window expires before the response arrives, the operator checks the registry, revokes any prior registration and issues a new token.

## Heartbeat

The server derives device identity from the device token. A controller keeps at most one heartbeat outstanding and retains job results until it receives a valid `200`. It sends its first heartbeat immediately after enrollment or boot. Subsequent requests follow the interval in `nextHeartbeatSeconds`.

```http
POST /api/device/v1/heartbeat HTTP/1.1
Host: pulse.example.com
Authorization: Bearer 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
Idempotency-Key: 598a22a1-245a-45b2-b037-d4cd0ab88cad
Content-Type: application/json

{"firmwareVersion":"1.0.0","appliedRevision":null}
```

Example `200` response:

```json
{
  "nextHeartbeatSeconds": 30,
  "desiredConfig": {"revision": 1, "values": {"sampleIntervalSeconds": 60}},
  "job": {"id": "21b6f549-22ab-4b1a-ae06-ee3666530dbe", "type": "check_health"}
}
```

The server atomically records the time of first receipt, the device report, and the job result if provided. A replay returns the stored response without updating last-seen time or repeating state changes. When the server has no work to deliver, it omits `desiredConfig` and `job`. Omission leaves applied configuration and previously delivered jobs in place.

## Configuration and jobs

- Revisions increase per device. A revision is immutable and contains a full configuration snapshot for the controller model and firmware version. To roll back, publish the previous settings under a new revision.
- The controller validates and atomically persists a new snapshot before reporting it. It skips revisions already applied or older. `appliedRevision` reports the snapshot in use and is `null` before any snapshot is applied.
- If the controller rejects a snapshot, it keeps its existing configuration and reports `configRejection` with the revision and reason `unsupported` or `invalid`. Redelivery of a rejected revision leaves the configuration unchanged. The server offers the desired revision until the controller confirms or rejects it, then waits for a new revision.
- The server sends at most one outstanding job to a device per heartbeat. Redelivery uses the original job UUID. v1 defines `check_health`, a local self-check that reports `succeeded` or `failed`. For an unknown job type the controller reports `unsupported`. Firmware updates require a separate artifact and rollback contract.
- The controller persists the terminal result by job UUID before sending it and reuses it on redelivery, including after a reboot. A crash before persistence can repeat the self-check. The server accepts identical results again. A contradictory result or an ID belonging to another device receives `409 state_conflict`. For delayed response replays, the controller retains acknowledged IDs and results for at least 24 hours. The server retains terminal results for at least 24 hours after receipt and may then remove them along with their job records.

## Errors and retries

Use a fresh UUID as the idempotency key for each logical POST. The key is scoped to the operation and the authenticated enrollment token or device identity. For a transport failure, `429` or `5xx`, resend the original key and the same JSON bytes. The server retains successful responses for 24 hours after processing and returns `409 idempotency_conflict` if the same key arrives with a different body. The server checks authorization before returning a stored response and saves the response in the same transaction as the state changes.

Start with a one-second retry delay. Double it up to five minutes with jitter. When present, `Retry-After` sets the minimum wait. Stop replaying the POST once the window from the first attempt has expired. For a heartbeat, start a new request with a fresh key and the current state, including any unacknowledged result. Temporary failures do not trigger enrollment.

| HTTP | Controller action |
| --- | --- |
| `400`, `413`, `415` | Correct the schema, size or content type before retrying |
| `401` | Stop using the credential and wait for operator action |
| `409 idempotency_conflict` | Stop replaying and report the key conflict |
| `409 state_conflict` | Record the conflict for diagnostics and send a new heartbeat without the conflicting report |
| `429`, `5xx`, or transport failure | Retry with backoff within the idempotency window |

Application errors contain a machine-readable `code`. Fall back to the HTTP status when an intermediary returns a non-JSON error. Request bodies and successful JSON response bodies are limited to 16 KiB in UTF-8.

## TLS and compatibility

Use HTTPS with TLS 1.2 or newer. The controller verifies the certificate chain, server name and validity period. Certificate failures block requests until trust or time is restored. Send credentials in the `Authorization` header, except for the device token in the initial enrollment body. The server stores token verifiers, excludes credentials and enrollment bodies from logs, and returns `Cache-Control: no-store`. Revocation applies to new requests and replays. An operator handles replacement of revoked credentials.

The `/v1/` path segment selects the protocol version. v1 allows additional optional fields. Receivers ignore unknown protocol fields at the top level, validate known fields and use their controller model's configuration schema. Adding required fields, introducing incompatible values or changing existing semantics requires a new major version. Controllers do not switch versions automatically. A `404` on a PDP route warrants checking the server address and version support.

[HTTP semantics and Retry-After (RFC 9110)](https://www.rfc-editor.org/rfc/rfc9110.html) · [TLS recommendations (RFC 9325)](https://www.rfc-editor.org/rfc/rfc9325.html)
