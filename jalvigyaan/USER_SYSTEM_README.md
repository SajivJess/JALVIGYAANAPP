# Jalvigyaan Marine Safety App - User Management System

This document describes the complete user registration, authentication, and management system for the Jalvigyaan Marine Safety App.

## 🏗️ Architecture Overview

### Backend (Flask + PostgreSQL)
- **Database**: PostgreSQL hosted on Supabase
- **API**: RESTful Flask backend with user management endpoints
- **Authentication**: JSON Web Token (JWT) based authentication
- **Database Schema**: Users table with comprehensive user data fields

### Frontend (Flutter)
- **HTTP Client**: Dio for API communication
- **State Management**: StatefulWidget for form and UI state
- **Navigation**: Material route-based navigation between screens
- **Data Models**: JSON serializable user models

## 📊 Database Schema

The `users` table contains the following fields:

```sql
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    mobile VARCHAR(10) NOT NULL,
    password VARCHAR(255) NOT NULL,
    age INTEGER,
    aadhaar_no VARCHAR(12),
    referral_code VARCHAR(50),
    address TEXT,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    points INTEGER DEFAULT 0
);
```

## 🛠️ Backend Implementation

### Files Created:
1. **`jalvigyaan-backend/run.py`** - Flask application entry point
2. **`jalvigyaan-backend/app/__init__.py`** - App factory pattern
3. **`jalvigyaan-backend/app/routes/user_routes.py`** - User API endpoints
4. **`jalvigyaan-backend/config/config.py`** - Database and app configuration
5. **`jalvigyaan-backend/init_db.py`** - Database initialization script

### API Endpoints:

#### GET `/api/health`
- Health check endpoint
- Returns: `{"status": "healthy", "database": "connected"}`

#### GET `/api/users`
- Get all users
- Returns: Array of user objects

#### GET `/api/users/<user_id>`
- Get specific user by ID
- Returns: User object

#### POST `/api/users`
- Create new user
- Body: User registration data
- Returns: Created user object

#### POST `/api/auth/login`
- User authentication
- Body: `{"email": "user@example.com", "password": "password123"}`
- Returns: `{"message": "Login successful", "user": {...}}`

## 📱 Frontend Implementation

### Files Created:
1. **`lib/models/user_profile_model.dart`** - User data models with JSON serialization
2. **`lib/services/user_api_service.dart`** - HTTP client service for API communication
3. **`lib/widgets/user_registration_form.dart`** - Comprehensive user registration form
4. **`lib/widgets/user_login_form.dart`** - User authentication form
5. **`lib/widgets/user_dashboard.dart`** - User profile and users list dashboard
6. **`lib/main_user_system.dart`** - Main app entry point

### Key Features:

#### User Registration Form
- **Email validation** with proper email format checking
- **Mobile number validation** with Indian format (+91 XXXXX-XXXXX)
- **Age validation** (13-120 years)
- **Aadhaar number validation** (12-digit Indian ID)
- **Indian states dropdown** with all 28 states and 8 union territories
- **Password strength validation** (8+ characters, mixed case, numbers, special chars)
- **Referral code support** (optional)
- **Address fields** with city and state
- **Form validation** with real-time error display
- **API integration** with loading states and error handling

#### User Login Form
- **Email/password authentication**
- **Form validation** with error messages
- **Loading states** during authentication
- **Navigation** to registration form
- **Auto-login to dashboard** on successful authentication

#### User Dashboard
- **User profile display** with all user information
- **Points system** display with visual badges
- **All users list** with search and refresh functionality
- **User identification** (current user highlighted)
- **Logout functionality**
- **Mobile-responsive design**

## 🔧 Setup Instructions

### Backend Setup:
1. Install dependencies: `pip install -r requirements.txt`
2. Set environment variables in `.env` file:
   ```
   SUPABASE_HOST=aws-1-ap-south-1.pooler.supabase.com
   SUPABASE_PORT=6543
   SUPABASE_DATABASE=postgres
   SUPABASE_USERNAME=postgres.your_project_id
   SUPABASE_PASSWORD=your_password
   ```
3. Initialize database: `python init_db.py`
4. Run server: `python run.py`

### Frontend Setup:
1. Install dependencies: `flutter pub get`
2. Generate JSON serialization: `flutter packages pub run build_runner build`
3. Update API base URL in `lib/services/user_api_service.dart`
4. Run app: `flutter run --target lib/main_user_system.dart`

## 📋 Usage Flow

1. **App Launch**: Opens to login screen
2. **New User**: Click "Create Account" to access registration form
3. **Registration**: Fill comprehensive form with all required details
4. **Account Creation**: Submit form to create account in database
5. **Login**: Use email and password to authenticate
6. **Dashboard**: View profile, points, and all users
7. **Logout**: Return to login screen

## 🎨 UI/UX Features

- **Material Design 3**: Modern Flutter UI components
- **Responsive Layout**: Works on different screen sizes
- **Loading States**: Visual feedback during API calls
- **Error Handling**: User-friendly error messages
- **Form Validation**: Real-time validation with visual cues
- **Indian Localization**: Indian states, mobile format, Aadhaar support
- **Color Scheme**: Teal-based theme with consistent branding

## 🔐 Security Features

- **Password Hashing**: Secure password storage in database
- **Input Validation**: Both client-side and server-side validation
- **Email Uniqueness**: Prevents duplicate email registration
- **Aadhaar Privacy**: Partial masking in display (****-****-1234)
- **CORS Protection**: Cross-origin request handling
- **SQL Injection Prevention**: Parameterized queries

## 🧪 Testing Instructions

### Manual Testing:
1. **Registration Flow**: Create new account with various input combinations
2. **Validation Testing**: Test form validation with invalid inputs
3. **Login Flow**: Test authentication with correct/incorrect credentials
4. **Dashboard**: Verify user data display and users list functionality
5. **API Testing**: Test backend endpoints using tools like Postman

### Test Data Examples:
```json
{
  "email": "test@example.com",
  "mobile": "9876543210",
  "password": "Test@123",
  "age": 25,
  "aadhaar_no": "123456789012",
  "city": "Mumbai",
  "state": "Maharashtra",
  "address": "123 Test Street, Test Area"
}
```

## 🚀 Production Deployment

### Backend Deployment:
- Deploy to cloud platforms (Heroku, AWS, GCP)
- Configure environment variables
- Set up database backup and monitoring
- Implement logging and error tracking

### Frontend Deployment:
- Build for production: `flutter build apk` or `flutter build web`
- Update API endpoints for production
- Configure app signing for Android/iOS
- Submit to app stores

## 📝 API Documentation

Complete API documentation with request/response examples:

### Create User
```http
POST /api/users
Content-Type: application/json

{
  "email": "user@example.com",
  "mobile": "9876543210",
  "password": "SecurePass123!",
  "age": 28,
  "city": "Delhi",
  "state": "Delhi"
}

Response: 201 Created
{
  "user_id": 1,
  "email": "user@example.com",
  "mobile": "9876543210",
  "age": 28,
  "city": "Delhi",
  "state": "Delhi",
  "points": 0
}
```

### User Login
```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

Response: 200 OK
{
  "message": "Login successful",
  "user": {
    "user_id": 1,
    "email": "user@example.com",
    "mobile": "9876543210",
    "age": 28,
    "city": "Delhi",
    "state": "Delhi",
    "points": 0
  }
}
```

## 💡 Future Enhancements

- JWT token expiration and refresh
- Password reset functionality
- Email verification
- Profile picture upload
- Enhanced security with 2FA
- Push notifications
- Social media integration
- Advanced user analytics
- Role-based access control
- Offline data synchronization

---

**Status**: ✅ Complete user management system with registration, authentication, and dashboard functionality.

**Technology Stack**: Flutter, Dart, Flask, PostgreSQL, Supabase, Material Design 3