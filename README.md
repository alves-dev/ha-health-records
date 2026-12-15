<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/health_records/brand/dark_logo.png">
    <img src="custom_components/health_records/brand/logo.png" alt="Health Records" width="480">
  </picture>
</p>

# Health Records

![Version](https://img.shields.io/badge/Version-2026.12.1-41BDF5?style=flat-square)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-41BDF5?logo=homeassistant)
![Marketplace](https://img.shields.io/badge/Marketplace-Custom%20Repository-18BC9C?style=flat-square)
[![Quality Gate](https://sonar.alves-dev.com/api/project_badges/measure?project=ha-health-records&metric=alert_status)](https://sonar.alves-dev.com/dashboard?id=ha-health-records)
[![Coverage](https://sonar.alves-dev.com/api/project_badges/measure?project=ha-health-records&metric=coverage)](https://sonar.alves-dev.com/dashboard?id=ha-health-records)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=alves-dev&repository=ha-health-records&category=integration)

Health Records keeps a family's health history in a local SQLite database under Home Assistant's configuration directory. It offers person profiles, dated records, categories, and an administrator-only sidebar panel. It does not interpret results or provide diagnoses.

## Features

- Automatically discovers configured `person.*` entities and keeps their profile identity stable through renames.
- Stores records locally, separately from Recorder.
- Starts with medical visit, lab, ophthalmology, dental, vaccine, surgery, treatment, and other categories.
- Includes the initial OD/OE vision prescription fields.
- Provides two aggregate sensors per active person. They are disabled by default; enabling them may expose aggregate states to Recorder and other HA users.
- Restricts the panel and data API to Home Assistant administrators.

## Marketplace availability

This integration is available as a Marketplace custom repository. Add `https://github.com/alves-dev/ha-health-records` as a custom repository with content type **Integration**. HACS can also install it as a custom repository.

<!-- ha-marketplace:exclude-start -->
## Manual installation on GitHub

Copy `custom_components/health_records` into `<config>/custom_components/health_records`, restart Home Assistant, then add **Health Records** from Settings → Devices & services. In HACS, add this repository as a custom integration.
<!-- ha-marketplace:exclude-end -->

## Using the panel

Open **Health Records** from the sidebar. The panel has views for overview, people, records, categories, and settings. Create or edit a dated record with tags, category fields, and external links; use the record list to search, filter, view details, or permanently delete a record after confirmation. The people view shows a timeline and numerical field chart. Categories and fields can be edited or archived. Settings can export a JSON backup and validate/import it in merge or replace mode. Data is stored in `/config/.storage/health_records.db`.

The database and exported JSON are not encrypted. Protect Home Assistant configuration backups and host access. Replace import creates a consistent database backup before changing data. For a manual copy, stop Home Assistant first or use SQLite's backup API. Deleting a record is permanent at the database level, but old backups may retain it.

## Privacy

The integration does not contact an external service, fetch reference URLs, or send telemetry. Sensor states contain only a count and the date of the last record. Do not enable them if other Home Assistant users or Recorder must not see this aggregate information.

## Technical documentation

- [Data model, WebSocket API, and architecture](docs/architecture.md)
- [Backup, privacy, and known implementation gaps](docs/privacy-and-backups.md)
- [Development and validation](docs/development.md)
- [Shared local Home Assistant environment](docs/local-home-assistant.md)
- [SDD implementation audit](docs/sdd-audit.md)
