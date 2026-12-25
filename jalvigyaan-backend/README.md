# Jalvigyaan Marine Safety Backend

A Flask backend API for the Jalvigyaan Marine Safety mobile application, providing REST endpoints for marine safety reporting, vessel tracking, and emergency services.

## Features

- **User Authentication & Authorization**: JWT-based authentication with role-based access control
- **Marine Safety Reporting**: Create, manage, and track marine safety incidents
- **Location Services**: Manage maritime locations, ports, hazards, and points of interest
- **Emergency Services**: High-priority emergency reporting with automated notifications

## API Endpoints

### Authentication (`/api/auth`)
- `POST /register` - User registration
- `POST /login` - User login
- `POST /refresh` - Refresh JWT token
- `GET /profile` - Get user profile
- `PUT /profile` - Update user profile

### Reports (`/api/reports`)
- `GET /` - Get all reports (with filtering)
- `POST /` - Create new report
- `GET /<id>` - Get specific report
- `PUT /<id>` - Update report
- `DELETE /<id>` - Delete report
- `POST /emergency` - Create emergency report

### Map & Location (`/api/map`)
- `GET /locations` - Get locations with filtering
- `POST /locations` - Create new location
- `PUT /locations/<id>` - Update location
- `GET /hazards` - Get marine hazards
- `GET /ports` - Get port information

### Users (`/api/users`)
- `GET /` - Get all users
- `GET /<id>` - Get specific user

## Installation

1. **Create a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # or
   source venv/bin/activate  # Linux/Mac
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   Create a `.env` file based on `.env.example`:
   ```bash
   cp .env.example .env
   # Then edit .env to add your API keys and database credentials
   ```

4. **PostgreSQL Database Setup:**
   ```sql
   -- Run these commands in PostgreSQL
   CREATE DATABASE jalvigyaan;
   CREATE USER jalvigyaan WITH PASSWORD 'password';
   GRANT ALL PRIVILEGES ON DATABASE jalvigyaan TO jalvigyaan;
   ```

5. **Run the application:**
   ```bash
   python app.py
   ```

   Or using Flask development server:
   ```bash
   flask run
   ```

The API will be available at `http://localhost:5000`

## Database Models

### User
- Authentication and profile information
- Maritime-specific fields (vessel info, license)
- Role-based permissions

### Report
- Marine safety incidents and observations
- Location and weather data
- Media attachments (images, audio)
- Status tracking and officer assignment

### Location
- Geographic points of interest
- Hazards, ports, and landmarks

## Security Features

- JWT-based authentication with refresh tokens
- Password hashing with Werkzeug
- CORS enabled for Flutter app integration
- Input validation and sanitization

## Deployment

### Docker Deployment
```bash
# Build and run with docker-compose
docker-compose up --build

# Or manual Docker deployment
docker build -t jalvigyaan-backend .
docker run -p 5000:5000 jalvigyaan-backend
```

### Production with Gunicorn
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Configuration

The application supports multiple environments:
- `development` - Debug mode enabled, SQLite database
- `production` - Optimized for production, PostgreSQL recommended
- `testing` - In-memory database for testing

## Integration with Flutter App

The backend is designed to work seamlessly with the Jalvigyaan Flutter mobile app:

- CORS enabled for cross-origin requests
- RESTful API design following mobile-friendly patterns
- JWT tokens for stateless authentication
- JSON responses optimized for mobile consumption
- File upload support for images and audio

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support, please contact the development team or create an issue on the project repository.