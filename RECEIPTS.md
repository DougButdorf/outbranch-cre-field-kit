# Receipts

Every signal carries a receipt so an agent or a person can check it without trusting us.

* `source_id`: the source's id in `connectors/sources.json`.
* `source_url`: the dataset endpoint.
* `record_url`: a URL that returns exactly this record, when the source supports it (Socrata: `?<id_field>=<value>`).
* `record_id`: the source's own id for the record.
* `retrieved_at`: UTC time we read it, ISO 8601.
* `content_sha256`: SHA-256 of the raw source record as canonical JSON: keys sorted, UTF-8, separators `,` and `:`, no extra whitespace, non-JSON values as strings. In Python: `hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")).hexdigest()`. This matches the collectors' `sha256_json`.
* `redistribution`: `verified` once the source's reuse terms are checked and allow republishing, otherwise `to_verify`. A record you can read is not automatically one you may republish.

To check a receipt, fetch `record_url`, hash the record the same way and compare. A source can change a record after we read it; a different hash then means the record changed, not that the signal was invented.
