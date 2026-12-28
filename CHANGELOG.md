# Changelog

All user-relevant changes are documented in this file.

## Unreleased

### Changed

- Redesigned category management with responsive cards, collapsible field lists, and field group and status details.

## [2026.12.2] - 2026-12-28

### Changed

- Clarified ophthalmology chart field selection with explicit OD/OE eye labels.
- Added persistent point values, date labels on the X axis, and numeric values on the Y axis.

## [2026.12.1] - 2026-12-14

### Added

- Added record editing, deletion, links, filters, category fields, charts, and JSON backup controls to the panel.
- Added category, field, and tag management through the administrator WebSocket API.
- Added backup validation/import and sensor refresh after record changes.

### Changed

- Improved the responsive panel layout and prevented stale frontend modules after deployment.
- Reduced record list responses to summary fields.

## [2026.12.0] - 2026-12-14

### Added

- Added local family profiles, initial health categories, and ophthalmology fields.
- Added an administrator-only panel, record creation, and aggregate sensors disabled by default.
