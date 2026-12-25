import requests
import os
import json
from dotenv import load_dotenv

load_dotenv()

def get_city_state(lat, lon):
    """Get city and state from lat/lon"""
    api_key = os.getenv('GOOGLE_MAPS_API_KEY')
    
    if not api_key:
        return {'city': None, 'state': None, 'error': 'No API key'}
    
    url = f"https://maps.googleapis.com/maps/api/geocode/json?latlng={lat},{lon}&key={api_key}"
    
    try:
        response = requests.get(url)
        data = response.json()
        
        if data['status'] == 'OK':
            city = None
            state = None
            
            for component in data['results'][0]['address_components']:
                types = component['types']
                
                if 'locality' in types:
                    city = component['long_name']
                if 'administrative_area_level_1' in types:
                    state = component['long_name']
            
            return {'city': city, 'state': state}
        else:
            return {'city': None, 'state': None, 'error': 'Location not found'}
            
    except:
        return {'city': None, 'state': None, 'error': 'Request failed'}

# Test
if __name__ == "__main__":
    test_coords = [
        [12.9716, 80.2946],  # Chennai
        [19.0760, 72.8777],  # Mumbai
        [28.7041, 77.1025]   # Delhi
    ]
    
    results = []
    for lat, lon in test_coords:
        result = get_city_state(lat, lon)
        results.append(result)
    
    print(json.dumps(results, indent=2))
