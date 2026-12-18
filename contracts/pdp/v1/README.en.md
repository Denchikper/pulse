# Pulse Device Protocol v1

[Русский](README.md) · [OpenAPI](openapi.yaml)

PDP is the controller management API. Controllers initiate HTTPS requests to report state and receive configuration and jobs. Time-series collection runs independently.

## Enrollment

The operator provisions the controller with the server address, a trusted CA and an expiring single-use enrollment token. The controller generates 32 random bytes with a cryptographically secure generator, encodes them as lowercase hex, and persists the resulting device token and the idempotency key before sending its first request.

An administrator issues a token with `POST /api/admin/v1/enrollments` and an administrative session. Send `identifier`, `profile_code`, and optionally `ttl_seconds` (1–86400, default 900). The response contains `enrollment_id`, `token` and `expires_at`. Transfer the token securely at issuance. `POST /api/admin/v1/enrollments/{enrollment_id}/revoke` revokes the enrollment token and, if already registered, the device credential. The reported model must match the bound profile.

```http
POST /api/device/v1/enrollment HTTP/1.1
Host: pulse.example.com
Authorization: Bearer example-enrollment-token
Idempotency-Key: 6cd8f77a-a6b8-4ed3-aa5d-bd413e868110
Content-Type: application/json

{"model":"WT32-ETH01","firmwareVersion":"1.0.0","deviceToken":"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}
```

The `201` response contains `deviceId`. The server atomically creates the device, binds the unique device token to it and consumes the enrollment token. An identical request within 24 hours returns the original `201` even if the consumed enrollment token has since expired. This exception applies only to the original request and an active registration. A consumed token with a new key receives `401`. Upon success, the controller persists `deviceId` and deletes the enrollment token. If the replay window expires before the response arrives, the operator checks the registry, revokes any prior registration and issues a new token.

> The heartbeat retry rules below are proposed in PLS-27.

## Heartbeat

The server derives device identity from the device token. A controller keeps at most one heartbeat outstanding and retains job results until it receives a valid `200`. It sends its first heartbeat immediately after enrollment or boot. Subsequent requests follow the interval in `nextHeartbeatSeconds`.

```http
POST /api/device/v1/heartbeat HTTP/1.1
Host: pulse.example.com
Authorization: Bearer 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
Idempotency-Key: 598a22a1-245a-45b2-b037-d4cd0ab88cad
Content-Type: application/json

{"sequence":1,"firmwareVersion":"1.0.0","appliedRevision":null}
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

Pulse currently returns a 30-second heartbeat interval. The administrative registry reports `offline` before the first heartbeat or after 90 seconds without a fresh accepted report. A replay does not extend availability. This API records configuration reports, while configuration and job publishers are separate features. Until jobs can be issued, a report containing a job result returns `409 unknown_job_result` without changing the device state.

## Configuration and jobs

- Revisions increase per device. A revision is immutable and contains a full configuration snapshot for the controller model and firmware version. To roll back, publish the previous settings under a new revision.
- The controller validates and atomically persists a new snapshot before reporting it. It skips revisions already applied or older. `appliedRevision` reports the snapshot in use and is `null` before any snapshot is applied.
- If the controller rejects a snapshot, it keeps its existing configuration and reports `configRejection` with the revision and reason `unsupported` or `invalid`. Redelivery of a rejected revision leaves the configuration unchanged. The server offers the desired revision until the controller confirms or rejects it, then waits for a new revision.
- The server sends at most one outstanding job to a device per heartbeat. Redelivery uses the original job UUID. v1 defines `check_health`, a local self-check that reports `succeeded` or `failed`. For an unknown job type the controller reports `unsupported`. Firmware updates require a separate artifact and rollback contract.
- The controller persists the terminal result by job UUID before sending it and reuses it on redelivery, including after a reboot. A crash before persistence can repeat the self-check. The server accepts identical results again. A contradictory result or an ID belonging to another device receives `409 state_conflict`. For delayed response replays, the controller retains acknowledged IDs and results for at least 24 hours. The server retains terminal results for at least 24 hours after receipt and may then remove them along with their job records.

## Errors and retries

| Operation | Identity and retained state | After expiry or replacement |
| --- | --- | --- |
| Enrollment | Enrollment token identity + UUID, request byte digest and original response for 24 hours after commit | A consumed token returns `401`. The operator checks prior registration before issuing a replacement. |
| Heartbeat | Device identity + increasing `sequence` and UUID. Keep the highest accepted sequence for the device lifetime and only its UUID, byte digest and response for up to 24 hours. | Reject any older sequence or an expired equal sequence with `409 stale_heartbeat`, without returning work or changing device state. Start a fresh report with a higher sequence. |
| Job result | Device identity + job UUID within the heartbeat. Keep the terminal outcome and job record for at least 24 hours after acceptance. | If the record is gone, return `409 unknown_job_result` without changes. Quarantine that outcome for operator diagnostics and send current state without it. Never execute the same job again because its result is unknown. |

Persist the counter and pending request before sending. Advance the counter for every new logical heartbeat and never reset it on reboot or token renewal. A controller that loses persistent state needs operator recovery and a new device identity. A successful response proves receipt only for its own request. A controller serializes requests, ignores responses to abandoned requests, and persists acknowledged job IDs and outcomes for at least 24 hours. A second report of the same job outcome is harmless while its record exists. A contradictory outcome or a job owned by another device is a state conflict.

Authenticate before consulting replay state. Atomically validate the sequence, record changes and cache the response at commit. A lost response retried with the same sequence, UUID and bytes returns the original `200` without touching `last_seen`. A changed body for the current UUID returns `409 idempotency_conflict`. An overtaken report cannot update the device snapshot, job state or `last_seen`, even if it arrives after a reboot. A higher sequence is a fresh report by definition: the server cannot infer the age of a previously unseen report from an unsynchronized device clock. The firmware abandons expired requests and captures current state for the next sequence.

Start retries at one second and double up to five minutes with jitter. Honor `Retry-After` as a minimum. Reuse the exact request on transport failures, `429` or `5xx` within 24 hours of first send.

| Example | HTTP response and controller action |
| --- | --- |
| The server commits heartbeat 12, but the reply is lost. The controller reboots and resends its persisted request within the window. | `200` with the saved response. Clear the acknowledged pending request. |
| The same UUID and sequence arrive with edited JSON. | `409 idempotency_conflict`. Stop replay, record diagnostics and build a fresh report. |
| A delayed heartbeat 12 arrives after heartbeat 13 committed. | `409 stale_heartbeat`. Ignore the old report and its response. |
| The token was revoked before the retry. | `401`. Stop using the credential and wait for an operator. |
| After 25 hours offline the device sends fresh heartbeat 14 with an unacknowledged result whose job record has expired. | `409 unknown_job_result`. Retain the outcome for diagnostics and send heartbeat 15 without it. |
| The reply is `409` with unreadable or unknown error details. | Stop replay of that request. Preserve any job outcome for diagnostics and send a fresh report without it. Do not treat the job as acknowledged. |
| `400`, `413`, `415` | Correct the schema, size or content type before retrying. |

Keeping every response for 24 hours can replay older acknowledgements but requires storage proportional to heartbeat rate and only recognizes stored requests. One replay slot plus a durable sequence rejects delayed reports even after their response has expired and keeps heartbeat replay storage bounded per device. The device must persist its counter across reboots. This draft adds a required field before protocol release. If a sequence-less v1 firmware has already been released, deploy this behavior under a new major version instead of silently changing v1.

Application errors contain a machine-readable `code`. Fall back to the HTTP status when an intermediary returns a non-JSON error. Request bodies and successful JSON response bodies are limited to 16 KiB in UTF-8.

## TLS and compatibility

Use HTTPS with TLS 1.2 or newer. The controller verifies the certificate chain, server name and validity period. Certificate failures block requests until trust or time is restored. Send credentials in the `Authorization` header, except for the device token in the initial enrollment body. The server stores token verifiers, excludes credentials and enrollment bodies from logs, and returns `Cache-Control: no-store`. Revocation applies to new requests and replays. An operator handles replacement of revoked credentials.

The `/v1/` path segment selects the protocol version. v1 allows additional optional fields. Receivers ignore unknown protocol fields at the top level, validate known fields and use their controller model's configuration schema. Adding required fields, introducing incompatible values or changing existing semantics requires a new major version. Controllers do not switch versions automatically. A `404` on a PDP route warrants checking the server address and version support.

[HTTP semantics and Retry-After (RFC 9110)](https://www.rfc-editor.org/rfc/rfc9110.html) · [TLS recommendations (RFC 9325)](https://www.rfc-editor.org/rfc/rfc9325.html)
