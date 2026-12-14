# Privacy and data protection

Records are stored locally in SQLite, without encryption at rest. Host administrators can read the file. Home Assistant backups should include the database and WAL/SHM sidecars when present. For a consistent manual copy, stop Home Assistant first. Keep a separate encrypted backup if the records require stronger protection.

The integration does not fetch user-entered URLs, send telemetry, or include record content in diagnostic logs. Aggregate sensors are disabled by default. If enabled, their states may be visible to HA users with entity access and stored by Recorder; configure Recorder exclusions if needed.

The integration does not yet provide the SDD's JSON backup/restore workflow. Do not rely on the in-panel export command as a complete backup: it currently exports database rows but does not yet implement validation or restore.
