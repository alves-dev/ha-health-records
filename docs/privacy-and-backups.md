# Privacy and data protection

Records are stored locally in SQLite, without encryption at rest. Host administrators can read the file. Home Assistant backups should include the database and WAL/SHM sidecars when present. For a consistent manual copy, stop Home Assistant first. Keep a separate encrypted backup if the records require stronger protection.

The integration does not fetch user-entered URLs, send telemetry, or include record content in diagnostic logs. Aggregate sensors are disabled by default. If enabled, their states may be visible to HA users with entity access and stored by Recorder; configure Recorder exclusions if needed.

The panel exports a versioned JSON envelope with all database tables. Import validates structure and foreign keys before changing the live database. Merge preserves identical IDs and aborts on divergent rows; replace requires explicit confirmation and creates a consistent SQLite backup beside the database before replacing records. Keep exported JSON files private: they are not encrypted.
