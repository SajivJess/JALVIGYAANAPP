# 🌊 Jalvigyaan — Marine Safety & Coastal Hazard Reporting App

<div align="center">

![Flutter](https://img.shields.io/badge/Flutter-3.x-02569B?style=for-the-badge&logo=flutter&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0%20API-000000?style=for-the-badge&logo=flask&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Schema-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Gemini%20%2B%20Whisper-4285F4?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)

**Pictorial-first, multilingual coastal hazard reporting Flutter app paired with an AI-assisted Flask & PostgreSQL emergency backend.**

</div>

---

## Purpose & What Problem It Solves

Coastal communities, fishermen, and maritime workers often face severe storms, rip currents, oil spills, and coastal flooding with delayed or fragmented emergency reporting:

1. **Literacy & Language Barriers:** Text-heavy emergency forms slow down stressed or low-literacy users speaking regional Indian languages.
2. **Dead-Zone / Offshore Connectivity:** Reports fail or vanish when coastal cell networks drop.
3. **Unstructured Media & Triage Bottlenecks:** Responders receive raw photos or voice clips in local languages without standardized urgency scores or nearest-shelter routing.

**Jalvigyaan** solves this with a **pictorial-first, offline-capable Flutter client** paired with an **AI processing backend** that detects languages, transcribes voice reports (Whisper), captions hazard photos & scores urgency (Google Gemini), maps nearest emergency shelters, and notifies coastal teams.

---

## Innovation & Key Highlights

- **Accessibility-First Pictorial UI:** Large icons, high-contrast cards, audio alarms (`assets/audio/`), and voice-prompt support designed for coastal users under stress.
- **Multimodal AI Triage Pipeline (`jalvigyaan-backend/`):** Combines Whisper speech-to-text (`audio_utils.py`), language detection & translation (`langdetect`, `deep-translator`), Gemini photo captioning (`image_caption.py`), structured urgency scoring (`report_analysis.py`), and GPS reverse geocoding (`location_extract.py`) with graceful fallback when keys are absent.
- **Offline Storage & Dynamic Server Discovery:** Local SQLite persistence (`offline_storage_service.dart`) plus in-app **Server Settings** (`server_settings.dart`) or compile-time `--dart-define=API_BASE_URL=...` configuration.
- **Gamified Community Credibility:** Points and verified reporting history encourage trustworthy local hazard alerts.

---

## Tech Stack

| Component | Technologies |
| :--- | :--- |
| **Mobile & Web App (`jalvigyaan/`)** | Flutter 3.x, Dart, SQLite (`sqflite`), Google Maps (`google_maps_flutter`), Camera, Audio Recording (`flutter_sound`), GPS (`geolocator`), Supabase storage support |
| **Backend API (`jalvigyaan-backend/`)** | Python 3.10–3.11, Flask, Flask-CORS, Psycopg2, Gunicorn, OpenAI Whisper, Pydub, Google Gemini, Deep-Translator |
| **Database & Infrastructure** | PostgreSQL (`jalvigyaan/database_schema.sql`), Docker Compose + Nginx (`jalvigyaan-backend/docker-compose.yml`) |

---

## Prerequisites & Step-by-Step Installation

### Prerequisites
- **Python 3.10 or 3.11** (recommended for Whisper/PyTorch compatibility) + **FFmpeg** (for audio conversion)
- **PostgreSQL 15+** *(or use Docker Compose)*
- **Flutter SDK 3.x** + Android Studio / Android Emulator (or Chrome for web preview)
- **Optional Keys:** Google Maps API key, Gemini API key, Supabase project (for media bucket storage)

### Step 1: Clone the Repository
```bash
git clone https://github.com/SajivJess/JALVIGYAANAPP.git
cd JALVIGYAANAPP
```

### Step 2: Set Up PostgreSQL Database
Create a local database and apply [`jalvigyaan/database_schema.sql`](jalvigyaan/database_schema.sql):
```sql
CREATE DATABASE jalvigyaan;
CREATE USER jalvigyaan WITH PASSWORD 'your_postgres_password';
GRANT ALL PRIVILEGES ON DATABASE jalvigyaan TO jalvigyaan;
```
Then run `jalvigyaan/database_schema.sql` against the `jalvigyaan` database.

### Step 3: Install & Start the Backend (`jalvigyaan-backend/`)
```bash
cd jalvigyaan-backend

# Create & activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit jalvigyaan-backend/.env with your DB_HOST, DB_NAME, DB_USER, DB_PASS (and optional GEMINI_API_KEY / SUPABASE_*)

# Run the API server on http://localhost:5000
python app.py
```
Verify `/health` returns `{"status": "healthy"}` at **http://localhost:5000/health**.
*(Alternatively, run `docker compose up --build -d` inside `jalvigyaan-backend/` after setting secrets in `docker-compose.yml` or `.env`.)*

### Step 4: Install & Run the Flutter App (`jalvigyaan/`)
Open a second terminal:
```bash
cd jalvigyaan
flutter pub get

# Option 1: Run on Android Emulator (connects to http://10.0.2.2:5000 by default)
flutter run -d android --dart-define=GOOGLE_MAPS_API_KEY=your_google_maps_key

# Option 2: Run against a custom backend URL or in Chrome
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:5000 --dart-define=GOOGLE_MAPS_API_KEY=your_google_maps_key
```
*(If building an Android APK that embeds `<meta-data android:name="com.google.android.geo.API_KEY">`, set your key inside `jalvigyaan/android/app/src/main/res/values/api_keys.xml` locally without committing it.)*

---

## Step-by-Step: How to Use Jalvigyaan

1. **Configure Backend Connection (Optional):**
   - If running the backend on another machine on your LAN, open **Server Settings** in the app, enter your server URL (e.g., `http://192.168.1.100:5000`), and tap **Test Connection** → **Save**.
2. **Register or Sign In:**
   - Create a coastal user account via registration (`POST /users`) or log in via `/login`.
   - *(Developers testing UI offline can compile with `--dart-define=ENABLE_DEMO_LOGIN=true` to use demo credentials `0000000000` / `demo123`.)*
3. **Submit a Marine Hazard Report:**
   - Open **Emergency Report** (or **WhatsApp Camera / Voice Recorder** screen), pick a hazard category, attach a photo or record voice audio in any language, verify your GPS pin, and submit to `POST /api/reports` or `POST /create-report`.
4. **View Live Alerts & Nearest Shelters:**
   - Check the **Alerts** view (`GET /alerts/recent`) or **Nearest Shelters** (`GET /api/shelters`, `POST /nearest_shelters`) for coastal safe zones.
   - Generate sample alerts locally for testing via `POST http://localhost:5000/alerts/sample`.

---

## Project Structure

```text
JALVIGYAANAPP/
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE                                  # MIT License
├── README.md
├── jalvigyaan/                              # Flutter mobile & web client
│   ├── pubspec.yaml
│   ├── database_schema.sql                  # PostgreSQL schema
│   ├── firestore_rules_production.txt       # Optional Firebase rules template
│   └── lib/
│       ├── config/                          # Compile-time API key & Supabase config
│       ├── models/                          # User & Shelter data models
│       ├── services/                        # API, offline SQLite, compression & alerts services
│       └── widgets/                         # Pictorial reporting, camera, voice, map & dashboard UI
└── jalvigyaan-backend/                      # Unified Flask + AI + PostgreSQL backend
    ├── .env.example
    ├── Dockerfile & docker-compose.yml
    ├── requirements.txt
    ├── app.py                               # Flask REST API (/health, /users, /login, /alerts, /api/reports, /api/shelters)
    ├── audio_utils.py                       # FFmpeg/pydub conversion + Whisper transcription
    ├── image_caption.py                     # Gemini image hazard captioning
    ├── report_analysis.py                   # Structured Gemini urgency & hazard classification
    ├── location_extract.py                  # Google Maps reverse geocoding
    └── shelters.json                        # Sample coastal shelter fixtures
```

---

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and [LICENSE](LICENSE) (MIT License).
