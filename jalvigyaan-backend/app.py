"""
Jalvigyaan Marine Safety - Unified Backend
Combines user management and AI-powered report processing
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
import psycopg2
import psycopg2.extras
from psycopg2 import IntegrityError
import uuid
from datetime import datetime
import tempfile
import json
import requests  # Added for Google Maps API
from werkzeug.utils import secure_filename

# AI Processing imports
try:
    print("🔄 Importing AI dependencies...")
    from langdetect import detect
    print("✅ langdetect imported successfully")
    from deep_translator import GoogleTranslator
    print("✅ deep_translator imported successfully")
    from supabase import create_client, Client
    print("✅ supabase imported successfully")
    
    # Import our NLP processing modules
    from audio_utils import is_audio, process_audio
    print("✅ audio_utils imported successfully")
    from image_caption import get_image_caption
    print("✅ image_caption imported successfully")
    from report_analysis import analyze_report
    print("✅ report_analysis imported successfully")
    from location_extract import get_city_state
    print("✅ location_extract imported successfully")
    
    AI_FEATURES_AVAILABLE = True
    print("✅ AI features available (Google Speech API + Gemini)")
except ImportError as e:
    print(f"⚠️  AI features not available - ImportError: {e}")
    print(f"⚠️  Failed import details: {type(e).__name__}: {str(e)}")
    AI_FEATURES_AVAILABLE = False
    # Create dummy functions for missing AI features
    def detect(text): return 'en'
    def get_image_caption(path): return None
    def analyze_report(text, caption): return None
    def get_city_state(lat, lon): return {'city': None, 'state': None}
    def process_audio(path): return None
    def is_audio(path): return False
except Exception as e:
    print(f"⚠️  AI features not available - Unexpected error: {e}")
    print(f"⚠️  Error details: {type(e).__name__}: {str(e)}")
    AI_FEATURES_AVAILABLE = False
    # Create dummy functions for missing AI features
    def detect(text): return 'en'
    def get_image_caption(path): return None
    def analyze_report(text, caption): return None
    def get_city_state(lat, lon): return {'city': None, 'state': None}
    def process_audio(path): return None
    def is_audio(path): return False

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Configure CORS for Flutter web and mobile - Allow all origins for development
CORS(app, 
     origins=["*"],
     allow_headers=["Content-Type", "Authorization", "Accept", "Origin", "X-Requested-With"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
     supports_credentials=True)

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,Accept,Origin,X-Requested-With')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'message': 'Jalvigyaan Marine Safety Backend',
        'timestamp': datetime.now().isoformat()
    })

# Google Maps API configuration
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASS"),
    "port": int(os.getenv("DB_PORT", 5432)),
}

# Supabase configuration
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
SUPABASE_BUCKET = os.getenv('SUPABASE_BUCKET', 'reports-media')

# Initialize Supabase client
supabase = None
if AI_FEATURES_AVAILABLE:
    try:
        print("🔄 Initializing Supabase client...")
        if SUPABASE_URL and SUPABASE_KEY:
            supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
            print("✅ Supabase client initialized successfully")
        else:
            print("⚠️  Missing Supabase credentials in environment variables")
    except Exception as e:
        print(f"❌ Failed to initialize Supabase client: {e}")
        print("⚠️  File uploads will not work without Supabase connection")
        supabase = None
else:
    print("⚠️  Supabase client not initialized (AI features not available)")

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)

# =============================================================================
# UTILITY FUNCTIONS FOR AI PROCESSING
# =============================================================================

def upload_file_to_supabase(file, file_type='media'):
    """
    Upload file to Supabase storage with unique naming
    For audio files, converts to MP3 format before upload
    Returns the public URL path of the uploaded file and local temp path for processing
    """
    if not supabase:
        print("❌ Supabase client not initialized")
        return None, None
        
    try:
        print(f"🔍 Starting upload process for {file.filename}")
        
        # Generate unique filename
        original_extension = os.path.splitext(secure_filename(file.filename))[1]
        
        # For audio files, always use .mp3 extension
        if file_type == 'audio':
            file_extension = '.mp3'
        else:
            file_extension = original_extension
            
        unique_filename = f"{file_type}_{uuid.uuid4()}{file_extension}"
        
        print(f"🔄 Uploading {unique_filename} to bucket {SUPABASE_BUCKET}")
        print(f"🔍 Original filename: {file.filename}")
        print(f"🔍 Original extension: {original_extension}")
        print(f"🔍 Target extension: {file_extension}")
        
        # Create temporary file to upload and keep for processing
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=original_extension)
        file.save(temp_file.name)
        temp_file.close()
        
        # Check if file was saved correctly
        if os.path.exists(temp_file.name):
            file_size = os.path.getsize(temp_file.name)
            print(f"✅ Temporary file created: {temp_file.name} ({file_size} bytes)")
        else:
            print(f"❌ Failed to create temporary file: {temp_file.name}")
            return None, None
        
        # Convert audio to MP3 if needed
        final_file_path = temp_file.name
        if file_type == 'audio' and original_extension.lower() != '.mp3':
            print(f"🔄 Converting {original_extension} to MP3...")
            
            # Read the original audio file data
            with open(temp_file.name, 'rb') as f:
                audio_data = f.read()
            
            try:
                # Use the new conversion utility
                from audio_utils import convert_to_mp3
                mp3_data = convert_to_mp3(audio_data, file.filename)
                
                # Save the converted MP3 data
                mp3_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                mp3_file.write(mp3_data)
                mp3_file.close()
                
                # Update the final file path
                final_file_path = mp3_file.name
                print(f"✅ Audio successfully converted to MP3: {len(mp3_data)} bytes")
                
                # Clean up original file
                os.unlink(temp_file.name)
                
            except Exception as e:
                print(f"❌ MP3 conversion failed: {e}")
                print(f"⚠️ Using original format: {original_extension}")
                # Keep original file_extension for upload
                file_extension = original_extension
        else:
            print(f"ℹ️ Audio is already in MP3 format or not an audio file")
        
        # Determine content type
        if file_extension.lower() == '.mp3':
            content_type = "audio/mp3"
        elif file_extension.lower() in ['.jpg', '.jpeg']:
            content_type = "image/jpeg"
        elif file_extension.lower() == '.png':
            content_type = "image/png"
        elif file_extension.lower() in ['.gif', '.webp']:
            content_type = f"image/{file_extension[1:]}"
        else:
            content_type = "application/octet-stream"
        
        print(f"🔍 Content type: {content_type}")
        
        # Upload to Supabase storage
        with open(final_file_path, 'rb') as f:
            print(f"🔄 Initiating Supabase storage upload...")
            result = supabase.storage.from_(SUPABASE_BUCKET).upload(
                unique_filename, f, file_options={"content-type": content_type}
            )
        
        print(f"📊 Upload result: {result}")
        print(f"📊 Upload result type: {type(result)}")
        
        # Check if upload was successful
        if hasattr(result, 'path') and result.path:
            # Get public URL
            public_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(unique_filename)
            print(f"✅ File uploaded successfully: {unique_filename}")
            print(f"📂 Public URL: {public_url}")
            return public_url, final_file_path
        else:
            print(f"❌ Upload failed - no path in result or path is empty")
            print(f"📊 Result attributes: {dir(result) if result else 'None'}")
            if result and hasattr(result, '__dict__'):
                print(f"📊 Result dict: {result.__dict__}")
            return None, None
            
    except Exception as e:
        print(f"❌ Exception during upload to Supabase: {e}")
        print(f"❌ Exception type: {type(e)}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        return None, None

def detect_language(text):
    """Detect language of text"""
    try:
        return detect(text)
    except:
        return 'en'  # Fallback if detection fails

def translate_to_english(text, src_lang):
    """Translate text to English"""
    if not AI_FEATURES_AVAILABLE:
        return text
    try:
        return GoogleTranslator(source=src_lang, target='en').translate(text)
    except:
        return text

def process_report_complete(image_path=None, audio_path=None, text_caption=None, media_url=None, audio_url=None):
    """
    Complete report processing pipeline that includes analysis
    """
    print(f"🔍 Starting process_report_complete with:")
    print(f"   - image_path: {image_path}")
    print(f"   - audio_path: {audio_path}")
    print(f"   - text_caption: {text_caption}")
    print(f"   - AI_FEATURES_AVAILABLE: {AI_FEATURES_AVAILABLE}")
    
    if not AI_FEATURES_AVAILABLE:
        print("❌ AI_FEATURES_AVAILABLE is False - returning null values")
        return {
            "image_caption": None,
            "speech_transcription": None,
            "processed_text": text_caption,
            "analysis": None,
            "media_url": media_url,
            "audio_url": audio_url
        }

    print("✅ AI_FEATURES_AVAILABLE is True - proceeding with AI processing")
    
    # Process image if provided
    image_caption = None
    if image_path:
        print(f"🖼️ Processing image: {image_path}")
        try:
            image_caption = get_image_caption(image_path)
            print(f"🖼️ Image caption result: {image_caption}")
        except Exception as e:
            print(f"❌ Image caption error: {e}")
            image_caption = None

    # Process audio or text
    speech_transcription = None
    processed_text = None

    if audio_path:
        print(f"🎵 Processing audio: {audio_path}")
        print(f"🔍 Audio file exists: {os.path.exists(audio_path) if audio_path else False}")
        if audio_path and os.path.exists(audio_path):
            file_size = os.path.getsize(audio_path)
            print(f"🔍 Audio file size: {file_size} bytes")
        
        try:
            # Process audio file
            speech_transcription = process_audio(audio_path)
            print(f"🎵 Speech transcription result: {speech_transcription}")
            processed_text = speech_transcription
        except Exception as e:
            print(f"❌ Speech transcription error: {e}")
            speech_transcription = None
            processed_text = None
    elif text_caption:
        print(f"📝 Processing text caption: {text_caption}")
        try:
            # Process text caption (translate if needed)
            detected_lang = detect_language(text_caption)
            if detected_lang != 'en':
                processed_text = translate_to_english(text_caption, detected_lang)
            else:
                processed_text = text_caption
            print(f"📝 Processed text result: {processed_text}")
        except Exception as e:
            print(f"❌ Text processing error: {e}")
            processed_text = text_caption

    # Analyze report using AI
    analysis = None
    try:
        print(f"🤖 Analyzing report with processed_text: '{processed_text}' and image_caption: '{image_caption}'")
        analysis = analyze_report(processed_text, image_caption)
        print(f"🤖 Analysis result: {analysis}")
    except Exception as e:
        print(f"❌ Report analysis error: {e}")
        analysis = None

    result = {
        "image_caption": image_caption,
        "speech_transcription": speech_transcription,
        "processed_text": processed_text,
        "analysis": analysis,
        "media_url": media_url,
        "audio_url": audio_url
    }
    
    print(f"📊 Final process_report_complete result:")
    print(f"   - image_caption: {result['image_caption']}")
    print(f"   - speech_transcription: {result['speech_transcription']}")
    print(f"   - processed_text: {result['processed_text']}")
    print(f"   - analysis: {result['analysis']}")
    print(f"   - media_url: {result['media_url']}")
    print(f"   - audio_url: {result['audio_url']}")
    
    return result

# =============================================================================
# USER MANAGEMENT ENDPOINTS
# =============================================================================

@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "message": "Jalvigyaan Marine Safety Backend"}), 200

@app.route("/users", methods=["GET"])
def get_users():
    """Get all users (does NOT return password)"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT user_id, age, email, mobile, aadhaar_no, referral_code, address, city, state, points FROM users;")
        rows = cur.fetchall()
        cur.close()
        conn.close()

        users = []
        for row in rows:
            users.append({
                "user_id": row[0],
                "age": row[1],
                "email": row[2],
                "mobile": row[3],
                "aadhaar_no": row[4],
                "referral_code": row[5],
                "address": row[6],
                "city": row[7],
                "state": row[8],
                "points": row[9],
            })
        return jsonify(users)
    except Exception as e:
        print(f"Error getting users: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/users", methods=["POST"])
def add_user():
    """Add a new user (accepts plain-text password)"""
    try:
        data = request.json or {}
        required_fields = ["email", "mobile", "city", "state", "aadhaar_no"]

        if not all(field in data for field in required_fields):
            missing_fields = [field for field in required_fields if field not in data or not data[field]]
            return jsonify({"error": f"Missing required fields: {', '.join(missing_fields)}"}), 400

        # Validate Aadhaar number format
        aadhaar_no = data.get("aadhaar_no", "").strip()
        if not aadhaar_no or len(aadhaar_no) != 12 or not aadhaar_no.isdigit():
            return jsonify({"error": "Aadhaar number must be exactly 12 digits"}), 400

        conn = get_db_connection()
        cur = conn.cursor()

        # Generate UUID for new user
        new_user_id = str(uuid.uuid4())

        cur.execute("""
            INSERT INTO users (user_id, age, email, mobile, aadhaar_no, referral_code, address, city, state, points, password)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING user_id;
        """, (
            new_user_id,
            data.get("age"),
            data["email"],
            data["mobile"],
            aadhaar_no,
            data.get("referral_code"),
            data.get("address"),
            data["city"],
            data["state"],
            data.get("points", 0),
            data.get("password")
        ))

        created_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"message": "User created successfully", "user_id": created_id}), 201
    except Exception as e:
        print(f"Error creating user: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/users/<user_id>", methods=["GET"])
def get_user(user_id):
    """Get one user by ID (does NOT return password)"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT user_id, age, email, mobile, aadhaar_no, referral_code, address, city, state, points
            FROM users WHERE user_id = %s;
        """, (user_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()

        if row:
            return jsonify({
                "user_id": row[0],
                "age": row[1],
                "email": row[2],
                "mobile": row[3],
                "aadhaar_no": row[4],
                "referral_code": row[5],
                "address": row[6],
                "city": row[7],
                "state": row[8],
                "points": row[9],
            })
        else:
            return jsonify({"error": "User not found"}), 404
    except Exception as e:
        print(f"Error getting user: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/login", methods=["POST"])
def login():
    """User login (checks mobile + password)"""
    try:
        data = request.json or {}
        mobile = data.get("mobile")
        password = data.get("password")

        if not mobile or not password:
            return jsonify({"error": "Mobile number and password are required"}), 400

        conn = get_db_connection()
        cur = conn.cursor()
        
        # First check if mobile number exists
        cur.execute("""
            SELECT user_id, age, email, mobile, aadhaar_no, referral_code, address, city, state, points, password
            FROM users
            WHERE mobile = %s
            LIMIT 1;
        """, (mobile,))
        row = cur.fetchone()
        
        if not row:
            cur.close()
            conn.close()
            return jsonify({"error": "Mobile number not found. Please check your mobile number or register first."}), 401
        
        # Check if password matches
        if row[10] != password:  # password is at index 10
            cur.close()
            conn.close()
            return jsonify({"error": "Incorrect password. Please try again."}), 401
        
        cur.close()
        conn.close()
        
        # Return user info (explicitly not returning password)
        user = {
            "user_id": row[0],
            "age": row[1],
            "email": row[2],
            "mobile": row[3],
            "aadhaar_no": row[4],
            "referral_code": row[5],
            "address": row[6],
            "city": row[7],
            "state": row[8],
            "points": row[9],
        }
        return jsonify({"message": "Login successful", "user": user}), 200
        
    except Exception as e:
        print(f"Error during login: {e}")
        return jsonify({"error": f"Login failed: {str(e)}"}), 500

# =============================================================================
# ALERTS MANAGEMENT ENDPOINTS  
# =============================================================================

@app.route("/alerts/recent", methods=["GET"])
def get_recent_alerts():
    """
    Get alerts from the past 24 hours for live alerts display
    Returns alerts with all relevant information including location, urgency, etc.
    """
    try:
        print("🔄 Fetching recent alerts (past 24 hours)...")
        
        # Query alerts from past 24 hours
        query = """
            SELECT 
                alert_id,
                alert_type,
                urgency,
                location,
                city,
                state,
                created_at,
                possible_end,
                message,
                broadcast_channels,
                teams_dispatched
            FROM public.alerts 
            WHERE created_at >= NOW() - INTERVAL '24 hours'
            ORDER BY created_at DESC, urgency DESC
            LIMIT 20
        """
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute(query)
        alerts = cursor.fetchall()
        cursor.close()
        conn.close()
        
        print(f"✅ Found {len(alerts)} recent alerts")
        
        # Convert alerts to proper format for JSON response
        formatted_alerts = []
        for alert in alerts:
            # Calculate time ago
            time_ago = _format_time_ago(alert['created_at'])
            
            # Map urgency to severity levels
            severity = _map_urgency_to_severity(alert['urgency'])
            
            # Get appropriate icon for alert type
            icon_name = _get_alert_icon(alert['alert_type'])
            
            formatted_alert = {
                'alert_id': str(alert['alert_id']),
                'title': alert['message'] or f"{alert['alert_type']} Alert".title(),
                'alert_type': alert['alert_type'],
                'severity': severity,
                'urgency': alert['urgency'],
                'time': time_ago,
                'created_at': alert['created_at'].isoformat() if alert['created_at'] else None,
                'possible_end': alert['possible_end'].isoformat() if alert['possible_end'] else None,
                'location': alert['location'],
                'city': alert['city'],
                'state': alert['state'],
                'icon': icon_name,
                'broadcast_channels': alert['broadcast_channels'] or [],
                'teams_dispatched': [str(team) for team in (alert['teams_dispatched'] or [])],
                'description': alert['message'] or f"{alert['alert_type']} reported in {alert['city'] or 'unknown location'}"
            }
            formatted_alerts.append(formatted_alert)
        
        return jsonify({
            "success": True,
            "alerts": formatted_alerts,
            "count": len(formatted_alerts),
            "last_updated": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching recent alerts: {e}")
        return jsonify({
            "success": False,
            "error": f"Failed to fetch alerts: {str(e)}",
            "alerts": [],
            "count": 0
        }), 500

def _format_time_ago(created_at):
    """Format created_at timestamp to human-readable time ago"""
    if not created_at:
        return "Unknown"
    
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    
    diff = now - created_at
    
    if diff.seconds < 60:
        return f"{diff.seconds}s ago"
    elif diff.seconds < 3600:
        return f"{diff.seconds // 60}m ago"
    elif diff.days < 1:
        return f"{diff.seconds // 3600}h ago"
    else:
        return f"{diff.days}d ago"

def _map_urgency_to_severity(urgency):
    """Map numeric urgency (1-10) to severity levels"""
    if urgency is None:
        return "info"
    elif urgency >= 8:
        return "emergency"
    elif urgency >= 5:
        return "warning"
    else:
        return "info"

def _get_alert_icon(alert_type):
    """Get appropriate icon name for alert type"""
    if not alert_type:
        return "warning"
    
    alert_type_lower = alert_type.lower()
    
    # Map alert types to appropriate icon names
    icon_mapping = {
        'tsunami': 'tsunami',
        'cyclone': 'cyclone', 
        'storm': 'storm',
        'high_swell': 'waves',
        'wind': 'air',
        'fog': 'foggy',
        'oil_spill': 'local_fire_department',
        'navigation': 'navigation',
        'fire': 'local_fire_department',
        'collision': 'warning',
        'medical': 'medical_services',
        'search_rescue': 'search',
        'weather': 'cloud',
        'mechanical': 'build',
        'general': 'warning'
    }
    
    # Try to find matching icon
    for key, icon in icon_mapping.items():
        if key in alert_type_lower:
            return icon
    
    # Default icon
    return "warning"

@app.route("/alerts/sample", methods=["POST"])
def create_sample_alerts():
    """
    Create sample alerts for testing the live alerts system
    This endpoint creates a few sample alerts with different severities and types
    """
    try:
        print("🔄 Creating sample alerts for testing...")
        
        # Sample alerts data
        sample_alerts = [
            {
                'alert_type': 'high_swell',
                'urgency': 9,
                'city': 'Chennai',
                'state': 'Tamil Nadu',
                'message': 'HIGH SWELL WARNING - Wave heights 4-6m expected',
                'location': {'coordinates': [80.2707, 13.0827], 'type': 'Point'},
                'possible_end': datetime.now().replace(hour=23, minute=59, second=59),
                'broadcast_channels': ['vhf_16', 'coastal_radio']
            },
            {
                'alert_type': 'wind',
                'urgency': 6,
                'city': 'Kochi',
                'state': 'Kerala',
                'message': 'STRONG WIND ADVISORY - Winds 25-35 knots from SW',
                'location': {'coordinates': [76.2673, 9.9312], 'type': 'Point'},
                'possible_end': datetime.now().replace(hour=18, minute=0, second=0),
                'broadcast_channels': ['vhf_16']
            },
            {
                'alert_type': 'oil_spill',
                'urgency': 8,
                'city': 'Mumbai',
                'state': 'Maharashtra',
                'message': 'OIL SPILL ALERT - Major spill reported near harbor',
                'location': {'coordinates': [72.8777, 19.0760], 'type': 'Point'},
                'broadcast_channels': ['vhf_16', 'coast_guard', 'emergency_services']
            },
            {
                'alert_type': 'fog',
                'urgency': 4,
                'city': 'Visakhapatnam',
                'state': 'Andhra Pradesh',
                'message': 'FOG WARNING - Visibility reduced to <1nm',
                'location': {'coordinates': [83.3015, 17.6868], 'type': 'Point'},
                'possible_end': datetime.now().replace(hour=10, minute=0, second=0),
                'broadcast_channels': ['vhf_16']
            },
            {
                'alert_type': 'navigation',
                'urgency': 3,
                'city': 'Goa',
                'state': 'Goa',
                'message': 'NAVIGATION AID FAILURE - Lighthouse beacon out of service',
                'location': {'coordinates': [74.1240, 15.2993], 'type': 'Point'},
                'broadcast_channels': ['vhf_16', 'port_authority']
            }
        ]
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        created_alerts = []
        
        for alert_data in sample_alerts:
            # Insert alert into database
            insert_query = """
                INSERT INTO public.alerts (
                    alert_type, urgency, city, state, message, 
                    location, possible_end, broadcast_channels, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                RETURNING alert_id, created_at
            """
            
            cursor.execute(insert_query, (
                alert_data['alert_type'],
                alert_data['urgency'],
                alert_data['city'],
                alert_data['state'],
                alert_data['message'],
                json.dumps(alert_data['location']) if alert_data.get('location') else None,
                alert_data.get('possible_end'),
                alert_data['broadcast_channels']
            ))
            
            result = cursor.fetchone()
            created_alerts.append({
                'alert_id': str(result[0]),
                'created_at': result[1].isoformat(),
                'alert_type': alert_data['alert_type'],
                'message': alert_data['message']
            })
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"✅ Created {len(created_alerts)} sample alerts")
        
        return jsonify({
            "success": True,
            "message": f"Created {len(created_alerts)} sample alerts",
            "alerts": created_alerts
        }), 201
        
    except Exception as e:
        print(f"❌ Error creating sample alerts: {e}")
        return jsonify({
            "success": False,
            "error": f"Failed to create sample alerts: {str(e)}"
        }), 500

# =============================================================================
# REPORTS API ENDPOINTS
# =============================================================================

@app.route('/api/reports', methods=['GET'])
def get_all_reports():
    """Get all reports with pagination and filtering"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        # Get query parameters
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        hazard_type = request.args.get('hazard_type')
        status = request.args.get('status')
        
        # Build query with filters
        query = """
        SELECT 
            report_id,
            reported_by,
            hazard_type,
            urgency,
            description,
            media_path,
            speech_transcription,
            audio_path,
            lat,
            lon,
            city,
            cluster_id,
            time_reported,
            ai_confidence,
            status,
            created_at,
            state
        FROM public.reports
        WHERE 1=1
        """
        
        params = []
        
        if hazard_type:
            query += " AND hazard_type = %s"
            params.append(hazard_type)
            
        if status:
            query += " AND status = %s"
            params.append(status)
            
        query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        print(f"🔍 Executing query: {query}")
        print(f"📊 Parameters: {params}")
        
        cursor.execute(query, params)
        reports = cursor.fetchall()
        
        # Convert to list of dictionaries
        reports_list = []
        for report in reports:
            report_dict = dict(report)
            # Convert UUID to string
            if report_dict.get('report_id'):
                report_dict['report_id'] = str(report_dict['report_id'])
            if report_dict.get('reported_by'):
                report_dict['reported_by'] = str(report_dict['reported_by'])
            if report_dict.get('cluster_id'):
                report_dict['cluster_id'] = str(report_dict['cluster_id'])
            # Convert datetime to ISO string
            if report_dict.get('time_reported'):
                report_dict['time_reported'] = report_dict['time_reported'].isoformat()
            if report_dict.get('created_at'):
                report_dict['created_at'] = report_dict['created_at'].isoformat()
            
            reports_list.append(report_dict)
        
        cursor.close()
        conn.close()
        
        print(f"✅ Found {len(reports_list)} reports")
        return jsonify({
            "success": True,
            "reports": reports_list,
            "total": len(reports_list),
            "limit": limit,
            "offset": offset
        })
        
    except Exception as e:
        print(f"❌ Error fetching reports: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Failed to fetch reports: {str(e)}"
        }), 500

@app.route('/api/reports/user/<user_id>', methods=['GET'])
def get_reports_by_user(user_id):
    """Get reports by specific user ID"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        # Get query parameters
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        hazard_type = request.args.get('hazard_type')
        status = request.args.get('status')
        
        # Build query for specific user
        query = """
        SELECT 
            report_id,
            reported_by,
            hazard_type,
            urgency,
            description,
            media_path,
            speech_transcription,
            audio_path,
            lat,
            lon,
            city,
            cluster_id,
            time_reported,
            ai_confidence,
            status,
            created_at,
            state
        FROM public.reports
        WHERE reported_by = %s
        """
        
        params = [user_id]
        
        if hazard_type:
            query += " AND hazard_type = %s"
            params.append(hazard_type)
            
        if status:
            query += " AND status = %s"
            params.append(status)
            
        query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        
        print(f"🔍 Fetching reports for user: {user_id}")
        print(f"📊 Query: {query}")
        print(f"📊 Parameters: {params}")
        
        cursor.execute(query, params)
        reports = cursor.fetchall()
        
        # Convert to list of dictionaries
        reports_list = []
        for report in reports:
            report_dict = dict(report)
            # Convert UUID to string
            if report_dict.get('report_id'):
                report_dict['report_id'] = str(report_dict['report_id'])
            if report_dict.get('reported_by'):
                report_dict['reported_by'] = str(report_dict['reported_by'])
            if report_dict.get('cluster_id'):
                report_dict['cluster_id'] = str(report_dict['cluster_id'])
            # Convert datetime to ISO string
            if report_dict.get('time_reported'):
                report_dict['time_reported'] = report_dict['time_reported'].isoformat()
            if report_dict.get('created_at'):
                report_dict['created_at'] = report_dict['created_at'].isoformat()
            
            reports_list.append(report_dict)
        
        cursor.close()
        conn.close()
        
        print(f"✅ Found {len(reports_list)} reports for user {user_id}")
        return jsonify({
            "success": True,
            "reports": reports_list,
            "user_id": user_id,
            "total": len(reports_list),
            "limit": limit,
            "offset": offset
        })
        
    except Exception as e:
        print(f"❌ Error fetching user reports: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Failed to fetch user reports: {str(e)}"
        }), 500

@app.route('/api/reports/<report_id>', methods=['GET'])
def get_report_by_id(report_id):
    """Get specific report by ID"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        query = """
        SELECT 
            report_id,
            reported_by,
            hazard_type,
            urgency,
            description,
            media_path,
            speech_transcription,
            audio_path,
            lat,
            lon,
            city,
            cluster_id,
            time_reported,
            ai_confidence,
            status,
            created_at,
            state
        FROM public.reports
        WHERE report_id = %s
        """
        
        print(f"🔍 Fetching report: {report_id}")
        
        cursor.execute(query, [report_id])
        report = cursor.fetchone()
        
        if not report:
            cursor.close()
            conn.close()
            return jsonify({
                "success": False,
                "error": "Report not found"
            }), 404
        
        # Convert to dictionary
        report_dict = dict(report)
        # Convert UUID to string
        if report_dict.get('report_id'):
            report_dict['report_id'] = str(report_dict['report_id'])
        if report_dict.get('reported_by'):
            report_dict['reported_by'] = str(report_dict['reported_by'])
        if report_dict.get('cluster_id'):
            report_dict['cluster_id'] = str(report_dict['cluster_id'])
        # Convert datetime to ISO string
        if report_dict.get('time_reported'):
            report_dict['time_reported'] = report_dict['time_reported'].isoformat()
        if report_dict.get('created_at'):
            report_dict['created_at'] = report_dict['created_at'].isoformat()
        
        cursor.close()
        conn.close()
        
        print(f"✅ Found report: {report_id}")
        return jsonify({
            "success": True,
            "report": report_dict
        })
        
    except Exception as e:
        print(f"❌ Error fetching report: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Failed to fetch report: {str(e)}"
        }), 500

@app.route('/api/reports', methods=['POST'])
def create_report_api():
    """
    Create a new report via REST API endpoint
    This endpoint provides the same functionality as /create-report
    but follows REST API conventions (POST /api/reports)
    """
    print("🔄 Creating report via /api/reports endpoint...")
    return create_report()

# =============================================================================
# AI-POWERED REPORT PROCESSING ENDPOINTS
# =============================================================================

@app.route('/create-report', methods=['POST'])
def create_report():
    """
    Complete endpoint to create a new report with file uploads, processing, and database storage
    Expected form data:
    - image: image file (optional)
    - audio: audio file (optional) 
    - caption: text caption (optional)
    - reported_by: UUID of user reporting (required)
    - lat: latitude (required)
    - lon: longitude (required)
    """
    try:
        print("🔄 Processing report submission...")
        
        # Define anonymous user UUID constant
        ANONYMOUS_USER_UUID = "2794077c-c7f1-4374-8942-a8c36757915a"
        
        # Debug: Show all incoming data
        print(f"🔍 Request method: {request.method}")
        print(f"🔍 Content-Type: {request.content_type}")
        print(f"🔍 Form data: {dict(request.form)}")
        print(f"🔍 Files: {list(request.files.keys())}")
        print(f"🔍 JSON data: {request.get_json() if request.is_json else 'No JSON'}")
        
        # Get form data
        if request.is_json:
            # Handle JSON requests
            json_data = request.get_json()
            reported_by = json_data.get('reported_by')
            lat = json_data.get('lat')
            lon = json_data.get('lon')
            text_caption = json_data.get('caption')
        else:
            # Handle form data requests
            reported_by = request.form.get('reported_by')
            lat = request.form.get('lat')
            lon = request.form.get('lon')
            text_caption = request.form.get('caption')
        
        # Debug: Show what we received
        print(f"🔍 Raw reported_by received: '{reported_by}'")
        print(f"🔍 Raw lat received: '{lat}'")
        print(f"🔍 Raw lon received: '{lon}'")
        print(f"🔍 Raw caption received: '{text_caption}'")
        
        # Handle anonymous users and validate UUID format
        if reported_by == "anonymous" or not reported_by or reported_by == "0":
            reported_by = ANONYMOUS_USER_UUID
            print(f"👤 Anonymous user report - using default UUID: {reported_by}")
        else:
            # Validate UUID format if provided
            try:
                import uuid as uuid_module
                uuid_module.UUID(str(reported_by))  # This will raise ValueError if invalid
                print(f"👤 User report from: {reported_by}")
            except ValueError:
                print(f"⚠️ Invalid UUID format for reported_by: {reported_by}, using anonymous UUID")
                reported_by = ANONYMOUS_USER_UUID
        
        # Validate required fields (lat, lon are required, reported_by can be None)
        if not lat or not lon:
            error_msg = f"Missing required fields. lat: '{lat}', lon: '{lon}'"
            print(f"❌ Validation error: {error_msg}")
            return jsonify({
                "error": error_msg,
                "received_data": {
                    "lat": lat,
                    "lon": lon,
                    "reported_by": reported_by,
                    "caption": text_caption
                }
            }), 400
        
        # Try to convert coordinates to float
        try:
            lat_float = float(lat)
            lon_float = float(lon)
        except (ValueError, TypeError) as e:
            error_msg = f"Invalid coordinate format. lat: '{lat}', lon: '{lon}'. Error: {str(e)}"
            print(f"❌ Coordinate conversion error: {error_msg}")
            return jsonify({
                "error": error_msg,
                "received_data": {
                    "lat": lat,
                    "lon": lon,
                    "lat_type": type(lat).__name__,
                    "lon_type": type(lon).__name__
                }
            }), 400
        
        # Get city and state from lat/lon
        print(f"🔍 Getting location info for coordinates: {lat_float}, {lon_float}")
        print(f"🔍 Runtime AI_FEATURES_AVAILABLE: {AI_FEATURES_AVAILABLE}")
        print(f"🔍 Runtime supabase client: {supabase is not None}")
        if AI_FEATURES_AVAILABLE:
            try:
                location_info = get_city_state(lat_float, lon_float)
                city = location_info.get('city')
                state = location_info.get('state')
                
                # Handle None values from API
                if not city:
                    city = "Unknown"
                if not state:
                    state = "Unknown"
                    
                if location_info.get('error'):
                    print(f"⚠️ Location API warning: {location_info['error']}")
                    city = "Unknown"
                    state = "Unknown"
            except Exception as e:
                print(f"🚨 Location API error: {e}")
                city = "Unknown"
                state = "Unknown"
        else:
            city = "Unknown"
            state = "Unknown"
        
        print(f"📍 Location found: {city}, {state}")
        
        # Handle file uploads
        image_file = request.files.get('image')
        audio_file = request.files.get('audio')
        
        # Debug: Show what files were received
        print(f"🖼️ Image file received: {image_file is not None}")
        if image_file:
            print(f"🖼️ Image filename: {image_file.filename}")
            print(f"🖼️ Image content type: {image_file.content_type}")
            print(f"🖼️ Image file size: {len(image_file.read())} bytes")
            image_file.seek(0)  # Reset file pointer after reading
        print(f"🎵 Audio file received: {audio_file is not None}")
        if audio_file:
            print(f"🎵 Audio filename: {audio_file.filename}")
            print(f"🎵 Audio content type: {audio_file.content_type}")
            print(f"🎵 Audio file size: {len(audio_file.read())} bytes")
            audio_file.seek(0)  # Reset file pointer after reading
        
        image_url = None
        audio_url = None
        local_image_path = None
        local_audio_path = None
        
        # Upload image to Supabase storage if provided
        if image_file:  # Temporarily removed AI_FEATURES_AVAILABLE check
            print(f"🔄 Attempting to upload image to Supabase...")
            print(f"🖼️ Image file details before upload: {image_file.filename}, {image_file.content_type}")
            image_url, local_image_path = upload_file_to_supabase(image_file, 'image')
            if not image_url:
                print(f"❌ Image upload failed - image_url is None!")
                print(f"❌ Skipping image processing but continuing with report...")
                image_url = None
                local_image_path = None
            else:
                print(f"✅ Image uploaded successfully: {image_url}")
        elif not image_file:
            print(f"ℹ️ No image file received in request")
        
        # Upload audio to Supabase storage if provided  
        if audio_file:  # Temporarily removed AI_FEATURES_AVAILABLE check
            print(f"🔄 Attempting to upload audio to Supabase...")
            print(f"🎵 Audio file details before upload: {audio_file.filename}, {audio_file.content_type}")
            
            # Validate audio format - prefer MP3
            original_extension = os.path.splitext(audio_file.filename)[1].lower()
            print(f"🔍 Audio file extension: {original_extension}")
            
            if original_extension not in ['.mp3', '.m4a', '.wav', '.aac']:
                print(f"❌ Unsupported audio format: {original_extension}")
                print(f"❌ Supported formats: .mp3, .m4a, .wav, .aac")
            else:
                audio_url, local_audio_path = upload_file_to_supabase(audio_file, 'audio')
                if not audio_url:
                    print(f"❌ Audio upload failed - audio_url is None!")
                    print(f"❌ Skipping audio processing but continuing with report...")
                    audio_url = None
                    local_audio_path = None
                else:
                    print(f"✅ Audio uploaded successfully: {audio_url}")
                    print(f"✅ Audio URL format: {audio_url}")
        elif not audio_file:
            print(f"ℹ️ No audio file received in request")
        
        # Process the report using AI functions
        result = process_report_complete(
            image_path=local_image_path,
            audio_path=local_audio_path,
            text_caption=text_caption,
            media_url=image_url,
            audio_url=audio_url
        )
        
        # Insert into database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        insert_query = """
            INSERT INTO public.reports (
                reported_by, hazard_type, urgency, description, 
                media_path, speech_transcription, audio_path, 
                lat, lon, city, state, ai_confidence, status
            ) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING report_id;
        """
        
        # Prepare data for insertion - prioritize AI generated content
        # Use AI image caption first, then processed text, then user caption as fallback
        description = result['image_caption'] or result['processed_text'] or text_caption or 'Report submitted'
        hazard_type = result['analysis'].hazard_type if result['analysis'] else 'general'
        urgency = result['analysis'].urgency_score if result['analysis'] else 5
        ai_confidence = 0.8 if result['analysis'] else 0.0
        
        # Debug logging
        print(f"📊 Description to save: {description}")
        print(f"📊 Image caption: {result['image_caption']}")
        print(f"📊 Processed text: {result['processed_text']}")
        print(f"📊 Text caption: {text_caption}")
        print(f"📊 Hazard type: {hazard_type}")
        print(f"📊 Urgency: {urgency}")
        print(f"📊 AI confidence: {ai_confidence}")
        print(f"📊 Reported by: {reported_by}")
        
        try:
            cursor.execute(insert_query, (
                reported_by,
                hazard_type,
                urgency,
                description,
                image_url,
                result['speech_transcription'],
                audio_url,
                float(lat),
                float(lon),
                city,
                state,
                ai_confidence,
                'active'
            ))
            
            # Get the generated report_id
            report_id = cursor.fetchone()[0]
            conn.commit()
            
        except psycopg2.IntegrityError as e:
            if "reports_reported_by_fkey" in str(e):
                # If foreign key constraint fails, insert with anonymous UUID
                print(f"⚠️ User {reported_by} not found in users table, using anonymous UUID")
                cursor.execute(insert_query, (
                    ANONYMOUS_USER_UUID,  # Use anonymous UUID instead of NULL
                    hazard_type,
                    urgency,
                    description,
                    image_url,
                    result['speech_transcription'],
                    audio_url,
                    float(lat),
                    float(lon),
                    city,
                    state,
                    ai_confidence,
                    'active'
                ))
                report_id = cursor.fetchone()[0]
                conn.commit()
            else:
                raise e
        cursor.close()
        conn.close()
        
        # Clean up temporary files
        if local_image_path and os.path.exists(local_image_path):
            os.unlink(local_image_path)
        if local_audio_path and os.path.exists(local_audio_path):
            os.unlink(local_audio_path)
        
        # Return success response
        response_data = {
            "success": True,
            "report_id": str(report_id),
            "ai_results": {
                "image_caption": result['image_caption'],
                "speech_transcription": result['speech_transcription'],
                "processed_text": result['processed_text'],
                "hazard_type": hazard_type,
                "urgency_score": urgency,
                "ai_confidence": ai_confidence
            },
            "location": {
                "city": city,
                "state": state,
                "lat": float(lat),
                "lon": float(lon)
            },
            "media_urls": {
                "image_url": image_url,
                "audio_url": audio_url
            }
        }
        
        if result['analysis']:
            response_data["ai_results"]["summary"] = result['analysis'].summary
        
        print(f"✅ Report {report_id} created successfully!")
        return jsonify(response_data), 201
        
    except Exception as e:
        print(f"❌ Error creating report: {e}")
        return jsonify({
            "error": "Internal server error", 
            "details": str(e)
        }), 500

# Legacy endpoint for backward compatibility
@app.route('/process', methods=['POST'])
def legacy():
    """Legacy endpoint - kept for backward compatibility"""
    try:
        image_file = request.files.get('image')
        image_path = None
        if image_file:
            image_path = os.path.join('uploads', image_file.filename)
            os.makedirs('uploads', exist_ok=True)
            image_file.save(image_path)

        caption_file = request.files.get('caption')
        caption_text = request.form.get('caption')
        caption_path_or_text = None
        if caption_file:
            caption_path_or_text = os.path.join('uploads', caption_file.filename)
            caption_file.save(caption_path_or_text)
        elif caption_text:
            caption_path_or_text = caption_text

        # Use the new processing function
        if caption_path_or_text and AI_FEATURES_AVAILABLE and is_audio(caption_path_or_text):
            result = process_report_complete(
                image_path=image_path,
                audio_path=caption_path_or_text
            )
        else:
            result = process_report_complete(
                image_path=image_path,
                text_caption=caption_path_or_text
            )

        # Legacy response format
        legacy_result = {
            "image_caption": result['image_caption'],
            "caption": result['processed_text'] or result['speech_transcription']
        }

        # Insert into DB (legacy behavior)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            insert_query = """
                INSERT INTO public.reports (description, speech_transcription) 
                VALUES (%s, %s);
            """
            cursor.execute(insert_query, (legacy_result['image_caption'], legacy_result['caption']))
            conn.commit()
            print("✅ Legacy report successfully added to the database!")
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"DB Insertion Error: {e}")

        return jsonify(legacy_result)
        
    except Exception as e:
        print(f"Legacy endpoint error: {e}")
        return jsonify({"error": "Legacy processing failed"}), 500

# =============================================================================
# GOOGLE MAPS INTEGRATION
# =============================================================================

def google_maps_distance(user_lat, user_lon, shelter_lat, shelter_lon):
    """Calculate distance using Google Maps Distance Matrix API"""
    url = (
        f"https://maps.googleapis.com/maps/api/distancematrix/json?"
        f"origins={user_lat},{user_lon}&destinations={shelter_lat},{shelter_lon}&key={GOOGLE_MAPS_API_KEY}"
    )
    try:
        response = requests.get(url, timeout=5).json()
        distance = response["rows"][0]["elements"][0]["distance"]["value"] / 1000  # in km
        return distance
    except Exception as e:
        print(f"❌ Google Maps API error: {e}")
        # Fallback to simple distance calculation
        import math
        R = 6371  # Earth radius in km
        lat1, lon1, lat2, lon2 = map(math.radians, [user_lat, user_lon, shelter_lat, shelter_lon])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c

@app.route("/nearest_shelters", methods=["POST"])
def nearest_shelters():
    """Find nearest shelters based on user location using Google Maps API"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        user_lat = float(data.get("latitude", 0))
        user_lon = float(data.get("longitude", 0))
        
        if user_lat == 0 or user_lon == 0:
            return jsonify({"error": "Invalid coordinates provided"}), 400
        
        print(f"🔍 Finding shelters near: {user_lat}, {user_lon}")
        
        # Load shelters from JSON file
        shelters_file = os.path.join(os.path.dirname(__file__), 'shelters.json')
        
        if not os.path.exists(shelters_file):
            return jsonify({"error": "Shelters data not found"}), 500
        
        with open(shelters_file, 'r', encoding='utf-8') as f:
            shelters = json.load(f)
        
        results = []
        for s in shelters:
            # Calculate distance using Google Maps API
            distance = google_maps_distance(user_lat, user_lon, s["Latitude"], s["Longitude"])
            
            results.append({
                "id": s["Sl. No"],
                "name": s["Official Name"],
                "designation": s.get("Designation", ""),
                "address": s["Address"],
                "contact": str(s["Contact"]),
                "latitude": s["Latitude"],
                "longitude": s["Longitude"],
                "distance": round(distance, 2),
                "zone": s.get("Zone", ""),
                "division": s.get("Division", ""),
                "google_maps_link": s.get("Google Maps Link", f"https://www.google.com/maps?q={s['Latitude']},{s['Longitude']}")
            })
        
        # Sort by distance and return top 10 nearest shelters
        results = sorted(results, key=lambda x: x["distance"])
        nearest_shelters = results[:10]
        
        print(f"✅ Found {len(nearest_shelters)} nearest shelters")
        
        return jsonify({
            "success": True,
            "user_location": {
                "latitude": user_lat,
                "longitude": user_lon
            },
            "shelters": nearest_shelters,
            "total_found": len(nearest_shelters)
        })
        
    except ValueError as e:
        return jsonify({"error": f"Invalid coordinates: {str(e)}"}), 400
    except Exception as e:
        print(f"❌ Error in nearest_shelters: {e}")
        return jsonify({"error": "Internal server error"}), 500

# =============================================================================
# SHELTER MANAGEMENT ENDPOINTS
# =============================================================================

@app.route('/api/shelters', methods=['GET'])
def get_shelters():
    """Get all emergency shelters"""
    try:
        # Load shelters from JSON file (can be replaced with database)
        shelters_file = os.path.join(os.path.dirname(__file__), 'shelters.json')
        
        if os.path.exists(shelters_file):
            with open(shelters_file, 'r', encoding='utf-8') as f:
                shelters_list = json.load(f)
                
                # Check if it's a list (our actual data) or dict with 'shelters' key
                if isinstance(shelters_list, list):
                    print(f"✅ Loaded {len(shelters_list)} shelters from file")
                    return jsonify({
                        "success": True,
                        "shelters": shelters_list
                    })
                elif isinstance(shelters_list, dict) and 'shelters' in shelters_list:
                    print(f"✅ Loaded {len(shelters_list['shelters'])} shelters from file")
                    return jsonify(shelters_list)
                else:
                    print("❌ Invalid shelter data format")
                    return jsonify({"error": "Invalid shelter data format", "success": False}), 500
        else:
            # Return sample shelters data if file doesn't exist
            sample_shelters = {
                "success": True,
                "shelters": [
                    {
                        "id": "1",
                        "name": "Chennai Emergency Shelter",
                        "address": "Marina Beach Road, Chennai, Tamil Nadu 600001",
                        "latitude": 13.0827,
                        "longitude": 80.2707,
                        "capacity": 500,
                        "current_occupancy": 120,
                        "contact_phone": "+91-44-1234-5678",
                        "contact_email": "chennai.shelter@marine.gov.in",
                        "shelter_type": "emergency",
                        "is_active": True,
                        "facilities": ["medical", "food", "communication", "power"]
                    },
                    {
                        "id": "2", 
                        "name": "Kochi Marine Rescue Center",
                        "address": "Marine Drive, Ernakulam, Kochi, Kerala 682031",
                        "latitude": 9.9312,
                        "longitude": 76.2673,
                        "capacity": 300,
                        "current_occupancy": 45,
                        "contact_phone": "+91-484-2345-678",
                        "contact_email": "kochi.rescue@marine.gov.in",
                        "shelter_type": "rescue_center",
                        "is_active": True,
                        "facilities": ["medical", "food", "rescue_boats", "communication"]
                    },
                    {
                        "id": "3",
                        "name": "Mumbai Harbor Safe Zone",
                        "address": "Colaba, Mumbai, Maharashtra 400005",
                        "latitude": 18.9220,
                        "longitude": 72.8347,
                        "capacity": 800,
                        "current_occupancy": 450,
                        "contact_phone": "+91-22-3456-789",
                        "contact_email": "mumbai.harbor@marine.gov.in",
                        "shelter_type": "safe_zone", 
                        "is_active": True,
                        "facilities": ["medical", "food", "communication", "power", "helicopters"]
                    }
                ]
            }
            print("⚠️ shelters.json not found, returning sample data")
            return jsonify(sample_shelters)
    
    except Exception as e:
        print(f"❌ Error loading shelters: {e}")
        return jsonify({
            "error": "Failed to load shelters",
            "success": False
        }), 500

# =============================================================================
# MAIN APPLICATION RUNNER
# =============================================================================

if __name__ == "__main__":
    print("🌊 Jalvigyaan Marine Safety - Unified Backend Starting...")
    print("=" * 60)
    
    # Test database connection
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        cur.close()
        conn.close()
        print("✅ Database connection successful!")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
    
    # Check AI capabilities
    ai_status = "✅ Enabled" if (AI_FEATURES_AVAILABLE and supabase) else "⚠️ Limited (missing dependencies or config)"
    print(f"🤖 AI Processing: {ai_status}")
    
    # Get port from environment or default to 5000
    port = int(os.environ.get('PORT', 5000))
    
    print(f"🚀 Server starting on port {port}...")
    print("📊 Available endpoints:")
    print("   • GET  /health - Health check")
    print("   • GET  /users - List all users")
    print("   • POST /users - Add new user")
    print("   • GET  /users/<id> - Get specific user")
    print("   • POST /login - User authentication")
    print("   • GET  /alerts/recent - Get alerts from past 24 hours")
    print("   • POST /alerts/sample - Create sample alerts for testing")
    print("   • GET  /api/reports - Get all reports (with pagination)")
    print("   • GET  /api/reports/user/<id> - Get reports by user ID")
    print("   • GET  /api/reports/<id> - Get specific report by ID")
    print("   • POST /api/reports - Create new report (with media)")
    print("   • GET  /api/shelters - Get all emergency shelters")
    print("   • POST /nearest_shelters - Find nearest shelters (Google Maps)")
    print("   • POST /create-report - AI-powered report creation")
    print("   • POST /process - Legacy compatibility endpoint")
    print("=" * 60)
    
    debug_mode = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(debug=debug_mode, host='0.0.0.0', port=port)
