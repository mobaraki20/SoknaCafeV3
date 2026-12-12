-- C06: multiple completed allocations, exactly one unresolved external transfer per session.
-- Existing historical rows remain legacy_full; no amount, snapshot or receipt is rewritten.
ALTER TABLE accommodation_transfers
 ADD COLUMN allocation_mode VARCHAR(20) NOT NULL DEFAULT 'legacy_full',
 ADD COLUMN prepare_request_id VARCHAR(96) NULL,
 ADD COLUMN prepare_fingerprint CHAR(64) NULL,
 ADD COLUMN expected_remaining_total BIGINT UNSIGNED NULL,
 ADD COLUMN selection_json JSON NULL,
 ADD COLUMN wire_invoice_snapshot_json JSON NULL,
 ADD COLUMN active_session_guard BIGINT UNSIGNED AS (CASE WHEN resolved_at IS NULL THEN session_id ELSE NULL END) PERSISTENT,
 ADD UNIQUE KEY uq_accommodation_active_session (active_session_guard),
 ADD UNIQUE KEY uq_accommodation_prepare_request (prepare_request_id),
 ADD KEY idx_accommodation_session (session_id,id),
 ADD CONSTRAINT ck_accommodation_allocation_mode CHECK (allocation_mode IN ('legacy_full','itemized')),
 DROP KEY uq_m511_accommodation_session;
