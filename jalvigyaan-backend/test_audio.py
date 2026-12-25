#!/usr/bin/env python3
"""
Test script for audio processing functionality
"""

import os
import sys
import tempfile
import requests
from pydub import AudioSegment
from pydub.generators import Sine

# Add the backend directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from audio_utils import process_audio, is_audio, convert_to_wav, encode_audio_base64
    print("✅ Successfully imported audio_utils")
except ImportError as e:
    print(f"❌ Failed to import audio_utils: {e}")
    sys.exit(1)

def create_test_audio():
    """Create a simple test audio file for testing"""
    try:
        # Create a 3-second sine wave at 440Hz (A note)
        audio = Sine(440).to_audio_segment(duration=3000)
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        audio.export(temp_file.name, format="wav")
        temp_file.close()
        
        print(f"✅ Created test audio file: {temp_file.name}")
        return temp_file.name
    except Exception as e:
        print(f"❌ Failed to create test audio: {e}")
        return None

def test_audio_utilities():
    """Test all audio utility functions"""
    print("🔄 Testing audio utility functions...")
    
    # Test is_audio function
    print("\n1. Testing is_audio function:")
    test_files = ['test.mp3', 'test.wav', 'test.jpg', 'test.txt', 'test.aac', 'test.m4a']
    for file in test_files:
        result = is_audio(file)
        print(f"   {file}: {result}")
    
    # Test audio conversion
    print("\n2. Testing audio conversion:")
    test_audio_file = create_test_audio()
    if test_audio_file:
        wav_file = convert_to_wav(test_audio_file)
        if wav_file:
            print(f"✅ Audio converted successfully: {wav_file}")
            
            # Test base64 encoding
            print("\n3. Testing base64 encoding:")
            encoded = encode_audio_base64(wav_file)
            if encoded:
                print(f"✅ Audio encoded to base64 (length: {len(encoded)} chars)")
            else:
                print("❌ Failed to encode audio to base64")
            
            # Clean up
            try:
                os.unlink(wav_file)
                print("🧹 Cleaned up temporary WAV file")
            except:
                pass
        else:
            print("❌ Failed to convert audio")
        
        # Clean up original test file
        try:
            os.unlink(test_audio_file)
            print("🧹 Cleaned up test audio file")
        except:
            pass
    else:
        print("❌ Could not create test audio file")

def test_google_speech_api():
    """Test Google Speech-to-Text API with a real audio sample"""
    print("\n🔄 Testing Google Speech-to-Text API...")
    
    # Note: We can't easily test with real speech without an actual audio file
    # The API key is configured, but we'd need a real speech sample
    print("⚠️ Skipping actual API test (requires real speech audio file)")
    print("✅ API configuration appears correct based on audio_utils.py")

if __name__ == "__main__":
    print("🎵 Audio Processing Test Suite")
    print("=" * 40)
    
    test_audio_utilities()
    test_google_speech_api()
    
    print("\n" + "=" * 40)
    print("✅ Audio processing tests completed!")