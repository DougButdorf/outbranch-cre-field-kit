# Receipts

Every signal carries a receipt so an agent or a person can check it without trusting us.

* `source_id`: the source's id in `connectors/sources.json`.
* `source_url`: the dataset endpoint.
* `record_url`: a URL that returns exactly this record, when the source supports it. For Socrata sources: `<source_url>?<id_field>=<value>`, with `id_field` from `connectors/sources.json`, and no `$select`.
* `record_id`: the source's own id for the record.
* `retrieved_at`: UTC time we read it, ISO 8601.
* `content_sha256`: SHA-256 of the raw source record as canonical JSON: keys sorted, UTF-8, separators `,` and `:`, no extra whitespace, non-JSON values as strings. In Python: `hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")).hexdigest()`. This matches the collectors' `sha256_json`. Hash the **full record exactly as `record_url` returns it** (default fields, no `$select` projection, no fields added or dropped), so anyone who fetches `record_url` can reproduce the hash. If a source returns the id as one of several rows, hash each row separately and note it in the connector.
* `redistribution`: `verified` once the source's reuse terms are checked and allow republishing, otherwise `to_verify`. A record you can read is not automatically one you may republish.

To check a receipt, fetch `record_url`, hash the record the same way and compare. A source can change a record after we read it; a different hash then means the record changed, not that the signal was invented.

When `redistribution` is `verified`, the source entry carries `terms_url` and a short `terms_summary` of what was read and when. Verified terms allow republishing individual records; the kit still ships loaders rather than bulk copies, and still leaves out personal contact details such as phone numbers.
