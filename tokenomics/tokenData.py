from django.conf import settings
import requests
import json

API_KEY = settings.CRYPTORANK_API_TOKEN

def fetch_cryptorank_data(total_tokens=500, limit_per_request=100):
    API_URL = "https://api.cryptorank.io/v1/currencies"
    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }
    all_data = []
    offset = 0
    while len(all_data) < total_tokens:
        params = {
            "api_key": API_KEY,
            "optionalFields": "images",
            "limit": limit_per_request,
            "offset": offset
        }
        try:
            response = requests.get(API_URL, headers=headers, params=params)
            response.raise_for_status()
            response_json = response.json()
            
            # Assuming the data is contained within a 'data' key in the JSON response
            data = response_json.get('data', [])

            all_data.extend(data)
            offset += limit_per_request

            # Break if there is no more data to fetch
            if not data:
                break
        
        except requests.exceptions.HTTPError as error:
            print(f"HTTP error occurred: {error}")
            break
        except Exception as error:
            print(f"An error occurred: {error}")
            break
    
    # Sort all data by market cap
    sorted_data = sorted(all_data, key=lambda x: x['rank'])

    return sorted_data[:total_tokens]


def fetch_global_market():
    API_URL = "    https://api.cryptorank.io/v1/global"
    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }
    params = {
        "api_key": API_KEY,
        "optionalFields": "images"
    }
    try:
        response = requests.get(API_URL, headers=headers, params=params)
        response.raise_for_status()
        response_json = response.json()
        return response_json
    
    except requests.exceptions.HTTPError as error:
        print(f"HTTP error occurred: {error}")
        return []
    except Exception as error:
        print(f"An error occurred: {error}")
        return []

