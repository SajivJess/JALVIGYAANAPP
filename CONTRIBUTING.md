# Contributing to Jalvigyaan

Thank you for contributing to **Jalvigyaan**!

## Setup Overview

1. **Backend (`jalvigyaan-backend/`):** Python 3.10–3.11 + PostgreSQL (`jalvigyaan/database_schema.sql`).
2. **Mobile App (`jalvigyaan/`):** Flutter 3.x + Android SDK.

## Security & Hygiene Rules

- Never commit `.env`, `api_keys.txt`, `local.properties`, `.flutter-plugins*`, `google-services.json`, or `*.jks`.
- Pass mobile Google Maps keys via `--dart-define=GOOGLE_MAPS_API_KEY=...` or Android resource config locally without committing production keys.
- Run `python -m compileall jalvigyaan-backend` and `flutter analyze` before opening a PR.
