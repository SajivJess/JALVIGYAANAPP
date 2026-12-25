import os
import whisper
from deep_translator import GoogleTranslator
from pydub import AudioSegment
import tempfile
import subprocess

def is_audio(file_path_or_text):
    """Check if file is an audio file based on extension"""
    audio_extensions = ['.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.webm', '.opus']
    return os.path.splitext(file_path_or_text)[1].lower() in audio_extensions

def convert_to_mp3(input_file_data, input_filename="audio_file"):
    """
    Convert any audio format to MP3 with high quality settings.
    
    Args:
        input_file_data: Binary audio data
        input_filename: Original filename (used to determine format)
        
    Returns:
        Binary MP3 data
    """
    try:
        # Get file extension to determine format
        file_ext = os.path.splitext(input_filename)[1].lower()
        print(f"🎵 Converting {file_ext} to MP3...")
        
        # Create temporary files
        with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as temp_input:
            temp_input.write(input_file_data)
            temp_input_path = temp_input.name
            
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_output:
            temp_output_path = temp_output.name
        
        try:
            # Try pydub first (faster and handles most formats)
            if file_ext in ['.m4a', '.aac', '.mp4']:
                audio = AudioSegment.from_file(temp_input_path, format='m4a')
            elif file_ext == '.wav':
                audio = AudioSegment.from_wav(temp_input_path)
            elif file_ext == '.mp3':
                # Already MP3, just optimize
                audio = AudioSegment.from_mp3(temp_input_path)
            else:
                # Try to detect format automatically
                audio = AudioSegment.from_file(temp_input_path)
            
            # Export as high-quality MP3
            audio.export(
                temp_output_path,
                format='mp3',
                bitrate='128k',
                parameters=['-q:a', '2']  # High quality setting
            )
            
            print(f"✅ Successfully converted {file_ext} to MP3 using pydub")
            
        except Exception as pydub_error:
            print(f"⚠️ pydub conversion failed: {pydub_error}")
            print("🔄 Trying ffmpeg conversion...")
            
            # Fallback to ffmpeg for problematic formats
            ffmpeg_cmd = [
                'ffmpeg', '-y',
                '-i', temp_input_path,
                '-codec:a', 'libmp3lame',
                '-b:a', '128k',
                '-ar', '44100',
                '-ac', '2',
                temp_output_path
            ]
            
            result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"ffmpeg conversion failed: {result.stderr}")
            
            print("✅ Successfully converted to MP3 using ffmpeg")
        
        # Read the converted MP3 data
        with open(temp_output_path, 'rb') as f:
            mp3_data = f.read()
        
        # Cleanup
        os.unlink(temp_input_path)
        os.unlink(temp_output_path)
        
        print(f"📦 MP3 conversion complete. Size: {len(mp3_data)} bytes")
        return mp3_data
        
    except Exception as e:
        print(f"❌ Audio conversion error: {str(e)}")
        # Cleanup on error
        try:
            if 'temp_input_path' in locals():
                os.unlink(temp_input_path)
            if 'temp_output_path' in locals():
                os.unlink(temp_output_path)
        except:
            pass
        raise e

def validate_audio_format(file_data, filename):
    """
    Validate that the audio file is in a supported format.
    
    Args:
        file_data: Binary audio data
        filename: Original filename
        
    Returns:
        bool: True if format is supported
    """
    try:
        supported_formats = ['.mp3', '.wav', '.m4a', '.aac', '.mp4', '.ogg', '.flac']
        file_ext = os.path.splitext(filename)[1].lower()
        
        if file_ext not in supported_formats:
            print(f"❌ Unsupported audio format: {file_ext}")
            return False
        
        # Check if file data is not empty
        if len(file_data) < 1024:  # Minimum reasonable file size
            print(f"❌ Audio file too small: {len(file_data)} bytes")
            return False
        
        print(f"✅ Audio format validated: {file_ext}, size: {len(file_data)} bytes")
        return True
        
    except Exception as e:
        print(f"❌ Audio validation error: {str(e)}")
        return False

def get_audio_info(audio_path):
    """Get audio file information"""
    try:
        audio = AudioSegment.from_file(audio_path)
        return {
            'duration': len(audio) / 1000,  # Duration in seconds
            'channels': audio.channels,
            'frame_rate': audio.frame_rate,
            'sample_width': audio.sample_width,
            'format': audio_path.split('.')[-1].lower()
        }
    except Exception as e:
        print(f"❌ Error getting audio info: {e}")
        return None

def convert_aac_to_mp3(aac_path, output_path):
    """Convert AAC audio to MP3 format"""
    try:
        audio = AudioSegment.from_file(aac_path, format="aac")
        audio.export(output_path, format="mp3")
        print(f"✅ Converted AAC to MP3 and saved as: {output_path}")
        return output_path
    except Exception as e:
        print(f"❌ Error converting AAC to MP3: {e}")
        return None

"""
Audio processing utility using Google Speech-to-Text API for speech-to-text conversion.
"""

import os
import tempfile
import requests
import json
from pydub import AudioSegment
from pydub.utils import which

def preprocess_mobile_audio(audio_path):
    """
    Preprocess mobile audio files for better speech recognition
    Handles common mobile audio issues like volume, noise, format
    """
    try:
        print(f"🔄 Preprocessing mobile audio: {audio_path}")
        
        # Load audio
        audio = AudioSegment.from_file(audio_path)
        
        # Get original info
        original_duration = len(audio) / 1000
        print(f"📊 Original: {original_duration:.2f}s, {audio.channels}ch, {audio.frame_rate}Hz")
        
        # Apply audio enhancements for mobile recordings
        # 1. Normalize volume
        audio = audio.normalize()
        
        # 2. Apply high-pass filter to reduce low-frequency noise
        # This helps with mobile mic noise
        audio = audio.high_pass_filter(80)  # Remove frequencies below 80Hz
        
        # 3. Convert to mono if stereo
        if audio.channels > 1:
            audio = audio.set_channels(1)
        
        # 4. Ensure optimal sample rate (16kHz is ideal for speech recognition)
        if audio.frame_rate != 16000:
            audio = audio.set_frame_rate(16000)
        
        # 5. Apply slight compression to even out volume levels
        audio = audio.compress_dynamic_range(threshold=-20.0, ratio=4.0, attack=5.0, release=50.0)
        
        # Create temporary processed file
        temp_processed = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        audio.export(temp_processed.name, format="wav")
        temp_processed.close()
        
        print(f"✅ Mobile audio preprocessed: {temp_processed.name}")
        return temp_processed.name
        
    except Exception as e:
        print(f"❌ Error preprocessing mobile audio: {e}")
        return audio_path  # Return original if preprocessing fails

# Google Speech-to-Text API configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_SPEECH_API_KEY")
GOOGLE_SPEECH_API_URL = f"https://speech.googleapis.com/v1/speech:recognize?key={GOOGLE_API_KEY}" if GOOGLE_API_KEY else None

print("🔄 Initializing Google Speech-to-Text API...")
if GOOGLE_API_KEY:
    print("✅ Google Speech API ready")
else:
    print("⚠️ Google Speech API not configured - speech transcription will not work")

def convert_to_wav(audio_path):
    """Convert audio file to WAV format for Google Speech API"""
    try:
        print(f"🔄 Converting audio to WAV format: {audio_path}")
        
        # Get audio info first for debugging
        info = get_audio_info(audio_path)
        if info:
            print(f"📊 Input audio: {info['duration']:.2f}s, {info['channels']} channels, {info['frame_rate']}Hz")
        
        # Load audio file with automatic format detection
        audio = AudioSegment.from_file(audio_path)
        
        # Convert to optimal format for Google Speech API
        audio = audio.set_channels(1)  # Convert to mono
        audio = audio.set_frame_rate(16000)  # Set sample rate to 16kHz
        
        # Normalize audio volume for better recognition
        audio = audio.normalize()
        
        # Create temporary WAV file
        temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        audio.export(temp_wav.name, format="wav")
        temp_wav.close()
        
        print(f"✅ Audio converted to WAV: {temp_wav.name}")
        return temp_wav.name
        
    except Exception as e:
        print(f"❌ Error converting audio to WAV: {e}")
        print(f"   File: {audio_path}")
        print(f"   Error type: {type(e).__name__}")
        return None

def encode_audio_base64(audio_path):
    """Encode audio file to base64 for Google Speech API"""
    import base64
    try:
        with open(audio_path, 'rb') as audio_file:
            audio_content = audio_file.read()
            return base64.b64encode(audio_content).decode('utf-8')
    except Exception as e:
        print(f"❌ Error encoding audio to base64: {e}")
        return None

def process_audio(audio_path):
    """
    Process audio file using Google Speech-to-Text API
    Returns transcribed text from the audio
    """
    if not audio_path or not os.path.exists(audio_path):
        print("❌ Invalid audio path")
        return None
        
    if not GOOGLE_API_KEY:
        print("❌ Google Speech API key not configured")
        return "Audio transcription unavailable (API key not configured)"
    
    try:
        print(f"🔄 Processing audio file: {audio_path}")
        
        # Get audio file information
        audio_info = get_audio_info(audio_path)
        if audio_info:
            print(f"📊 Audio info: {audio_info['duration']:.2f}s, {audio_info['format'].upper()}")
            
            # Check audio duration (Google Speech API has limits)
            if audio_info['duration'] > 60:  # 1 minute limit for synchronous requests
                print("⚠️ Audio longer than 60 seconds, using longer timeout")
                # For longer audio, we'll use a longer timeout
            elif audio_info['duration'] < 1.0:  # Too short
                print("⚠️ Audio too short (less than 1 second), may not contain speech")
                return "Audio recording too short for transcription"
            else:
                print(f"✅ Audio duration optimal for transcription: {audio_info['duration']:.2f}s")
        
        # Preprocess mobile audio for better recognition
        preprocessed_path = preprocess_mobile_audio(audio_path)
        
        # Convert audio to WAV format
        wav_path = convert_to_wav(preprocessed_path)
        if not wav_path:
            # Clean up preprocessed file if it's different from original
            if preprocessed_path != audio_path and os.path.exists(preprocessed_path):
                os.unlink(preprocessed_path)
            return None
        
        # Encode audio to base64
        audio_content = encode_audio_base64(wav_path)
        if not audio_content:
            # Clean up temp file
            if os.path.exists(wav_path):
                os.unlink(wav_path)
            return None
        
        # Prepare request payload for Google Speech API
        payload = {
            "config": {
                "encoding": "LINEAR16",
                "sampleRateHertz": 16000,
                "languageCode": "en-US",
                "alternativeLanguageCodes": ["hi-IN", "ta-IN", "te-IN", "mr-IN", "kn-IN", "ml-IN"],  # Indian languages
                "enableAutomaticPunctuation": True,
                "enableWordTimeOffsets": False,
                "model": "latest_long",  # Best model for longer audio
                "useEnhanced": True  # Enhanced model for better accuracy
            },
            "audio": {
                "content": audio_content
            }
        }
        
        # Make API request to Google Speech-to-Text
        print("🔄 Sending request to Google Speech-to-Text API...")
        headers = {
            "Content-Type": "application/json"
        }
        
        response = requests.post(GOOGLE_SPEECH_API_URL, 
                               headers=headers, 
                               data=json.dumps(payload),
                               timeout=60 if audio_info and audio_info['duration'] > 30 else 45)  # Adaptive timeout
        
        # Clean up temporary files
        if os.path.exists(wav_path):
            os.unlink(wav_path)
        if preprocessed_path != audio_path and os.path.exists(preprocessed_path):
            os.unlink(preprocessed_path)
        
        if response.status_code == 200:
            result = response.json()
            
            if 'results' in result and len(result['results']) > 0:
                # Extract transcription from first result
                transcript = result['results'][0]['alternatives'][0]['transcript']
                confidence = result['results'][0]['alternatives'][0].get('confidence', 0.0)
                
                # Get language detection from the response
                detected_language = result.get('results', [{}])[0].get('languageCode', 'en-US')
                
                print(f"✅ Speech-to-text successful!")
                print(f"🔤 Transcription: {transcript}")
                print(f"📊 Confidence: {confidence:.2f}")
                print(f"🌐 Detected language: {detected_language}")
                
                return transcript
            else:
                print("⚠️ No speech detected in audio")
                print("💡 Tips: Ensure audio has clear speech, minimal background noise")
                return None
        else:
            print(f"❌ Google Speech API error: {response.status_code}")
            try:
                error_detail = response.json()
                print(f"Error details: {error_detail}")
            except:
                print(f"Response: {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        print("❌ Google Speech API request timed out")
        print("💡 Try with shorter audio files or check network connection")
        return None
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error with Google Speech API: {e}")
        return None
    except Exception as e:
        print(f"❌ Error processing audio with Google Speech API: {e}")
        print(f"   Error type: {type(e).__name__}")
        return None
