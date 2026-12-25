# Jalvigyaan Marine Safety App - Clean Codebase Structure

## 📁 **Current Project Structure**

```
jalvigyaan/
├── lib/
│   ├── config/
│   │   └── api_keys.dart           # API keys configuration
│   ├── models/
│   │   └── user_model.dart         # User data model
│   ├── services/
│   │   └── user_api_service.dart   # HTTP API service
│   ├── widgets/
│   │   ├── user_dashboard.dart     # User dashboard UI
│   │   ├── user_login_form.dart    # Login form UI
│   │   └── user_registration_form.dart # Registration form UI
│   ├── main.dart                   # Original main entry point
│   └── main_user_system.dart       # User system main entry
├── pubspec.yaml                    # Dependencies (cleaned)
└── README files...
```

## ✅ **Files Removed (Cleanup)**

### **Old Models:**
- ❌ `user_profile_model.dart` (replaced with `user_model.dart`)
- ❌ `user_profile_model.g.dart` (generated file)
- ❌ `report_model.dart` (unused)
- ❌ `models/api/` (entire directory - unused API models)

### **Old Services:**
- ❌ `auth_service.dart` (replaced with `user_api_service.dart`)
- ❌ `firebase_service.dart` (not using Firebase)
- ❌ `service_manager.dart` (unnecessary)
- ❌ `services/api/` (entire directory - unused API services)

### **Old Pages:**
- ❌ `enhanced_reports_page.dart` (unused)
- ❌ `report_page.dart` (unused)
- ❌ `map_page.dart` (unused)
- ❌ `map_page_integrated.dart` (unused)
- ❌ `settings_page.dart` (unused)
- ❌ `components.dart` (unused)

### **Old Widgets:**
- ❌ `auth_widget.dart` (replaced with user login/registration forms)
- ❌ `create_report_widget.dart` (unused)
- ❌ `reports_list_widget.dart` (unused)

### **Old Main Files:**
- ❌ `main_new.dart` (duplicate)
- ❌ `app.dart` (unused)

### **Old Auth System:**
- ❌ `auth/` (entire directory - replaced with user widgets)
  - `auth_wrapper.dart`
  - `backend_auth_wrapper.dart`
  - `forgot_password_page.dart`
  - `login_page.dart`
  - `signup_page.dart`

### **Old Config:**
- ❌ `api_config.dart` (unused)
- ❌ `firebase_options.dart` (not using Firebase)

## 📦 **Dependencies Cleaned**

### **Removed Dependencies:**
- Firebase (core, auth, firestore, storage)
- Google Maps
- Camera & Image Picker
- TTS & Speech Recognition
- Location Services
- Audio Recording
- File Storage
- JWT Handling
- Secure Storage
- SVG Support
- Permission Handling

### **Kept Dependencies:**
- ✅ `flutter` (core)
- ✅ `cupertino_icons` (icons)
- ✅ `http` (API communication)
- ✅ `json_annotation` (JSON serialization)

## 🎯 **Current Functionality**

The app now focuses solely on **User Management**:

1. **User Registration** - Complete form with all database fields
2. **User Login** - Email/password authentication  
3. **User Dashboard** - Profile display and user list
4. **API Integration** - HTTP communication with Flask backend
5. **Database Integration** - PostgreSQL via Flask API

## 🚀 **Benefits of Cleanup**

- **Reduced App Size**: Removed 30+ unused dependencies
- **Faster Build Times**: Less code to compile
- **Cleaner Architecture**: Clear separation of concerns
- **Easier Maintenance**: Only essential files remain
- **Better Performance**: Fewer imports and dependencies

## 📋 **Usage**

Run the clean user system:
```bash
flutter run --target lib/main_user_system.dart
```

The app will open to the login screen with full user management functionality.