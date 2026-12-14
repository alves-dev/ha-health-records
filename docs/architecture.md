# Architecture

The integration is a single Config Flow entry. `aiosqlite` stores data in `.storage/health_records.db`; the database uses foreign keys, WAL, busy timeout, and a process-local write lock. Version 1 creates the tables and indexes described in the SDD. Seed categories and ophthalmology fields are inserted only when no categories exist.

`RecordsService` owns domain operations. The WebSocket transport is under `health_records/` and checks administrator status on every command. The initial API exposes overview, persons/categories listing, record listing/get/create/update/delete, and JSON export. Every operation returns standard Home Assistant WebSocket results/errors; storage errors are generic to avoid leaking record content.

Person identity is reconciled from the entity registry's stable `unique_id`; the display name and entity ID can change without changing the local profile UUID. Sensors use local person UUIDs and contain only aggregate values.

The current panel is a bundled JavaScript module with native Home Assistant theme variables and no CDN. Its first iteration supports overview and record creation. Full CRUD, dynamic field editing, filtering, charting, import/restore, tag administration, and translations inside the panel remain to be implemented against the SDD.
