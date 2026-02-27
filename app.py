import json
import uuid
import re
from flask import Flask, render_template, request, jsonify
import requests
import os
from dotenv import load_dotenv
import ai_service

load_dotenv()

app = Flask(__name__)

# In-memory database
APPLICATIONS_DB = {}

# Load Schemes Data
def load_schemes():
    try:
        with open('data/schemes.json', 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading schemes: {e}")
        return []

SCHEMES = load_schemes()

# Simple NLP Rule-based extraction
def extract_profile_nlp(text):
    text = text.lower()
    profile = {
        "age": None,
        "state": None,
        "income": None,
        "crop": None,
        "land_owner": False
    }
    
    # Simple age extraction
    age_match = re.search(r'(\d+)\s*y(ea)?r', text)
    if age_match:
        profile["age"] = int(age_match.group(1))
    
    # simple income extraction (Lakh)
    income_match = re.search(r'(\d+(\.\d+)?)\s*lakh', text)
    if income_match:
        profile["income"] = int(float(income_match.group(1)) * 100000)
    else:
        # Check standard digits for income
        income_match_2 = re.search(r'(earn|earning|income)\s*(is|of)?\s*(\d+)', text)
        if income_match_2:
            profile["income"] = int(income_match_2.group(3))

    
    # Simple states extraction
    states = ["andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh", "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka", "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram", "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu", "telangana", "tripura", "uttar pradesh", "uttarakhand", "west bengal"]
    for s in states:
        if s in text:
            profile["state"] = s.title()
            break
            
    # Simple crop extraction
    crops = ["wheat", "rice", "cotton", "sugarcane", "maize", "millet", "millets", "pulses", "mustard", "soyabean", "organic", "oil palm"]
    for c in crops:
        if c in text:
            # Reverting generic 'organic' back to title case, or keeping it lowercase depending
            if c == "millet": c = "millets" # align with json
            profile["crop"] = c.title()
            break
            
    # Simple land owner extraction
        
    if "own" in text and "land" in text:
        profile["land_owner"] = True
    elif "landless" in text:
        profile["land_owner"] = False
    elif "have" in text and "acre" in text:
        profile["land_owner"] = True
        
    return profile

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/profile/nlp', methods=['POST'])
def parse_nlp():
    data = request.json
    text = data.get('text', '')
    
    profile = ai_service.extract_profile_ai(text)
    if profile:
        profile["_ai_enhanced"] = True
    else:
        profile = extract_profile_nlp(text)
        profile["_ai_enhanced"] = False
        
    return jsonify(profile)

@app.route('/api/schemes', methods=['POST'])
def get_schemes():
    profile = request.json
    
    eligible = []
    ineligible = []
    
    # Process profile defaults
    user_state = (profile.get('state') or '').title()
    user_crop = (profile.get('crop') or '').title()
    try:
        user_income = int(profile.get('income')) if profile.get('income') else 0
    except (ValueError, TypeError):
        user_income = 0
    user_land_owner = profile.get('land_owner') in [True, 'true', 'Yes']

    for scheme in SCHEMES:
        is_eligible = True
        
        # State Check
        if "All" not in scheme["applicable_states"]:
            if user_state not in scheme["applicable_states"]:
                is_eligible = False
                
        # Crop Check
        if is_eligible and "All" not in scheme["crop_applicability"]:
            if user_crop not in scheme["crop_applicability"]:
                is_eligible = False
                
        # Income limit
        if is_eligible and scheme.get("income_limit"):
            if user_income > scheme["income_limit"]:
                is_eligible = False
                
        # Land Check
        if is_eligible and scheme.get("land_owner_required"):
            if not user_land_owner:
                is_eligible = False
                
        if is_eligible:
            scheme_copy = dict(scheme)
            explanation = ai_service.generate_eligibility_explanation(profile, scheme)
            scheme_copy["ai_explanation"] = explanation
            eligible.append(scheme_copy)
        else:
            scheme_copy = dict(scheme)
            reason = ai_service.generate_ineligibility_reason(profile, scheme)
            scheme_copy["ai_ineligibility_reason"] = reason
            ineligible.append(scheme_copy)
            
    return jsonify({"schemes": eligible, "ineligible": ineligible})

@app.route('/api/simplify-steps', methods=['POST'])
def api_simplify_steps():
    data = request.json
    steps = data.get('steps', [])
    simplified = ai_service.simplify_steps(steps)
    return jsonify({"steps": simplified, "_ai_enhanced": simplified != steps})

@app.route('/api/apply', methods=['POST'])
def apply():
    data = request.json
    scheme_id = data.get('scheme_id')
    scheme_name = data.get('scheme_name')
    
    # Generate ID: JS-YYYY-XXX
    from datetime import datetime
    import random
    import string
    
    year = datetime.now().year
    random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=3))
    app_id = f"JS-{year}-{random_chars}"
    
    APPLICATIONS_DB[app_id] = {
        "scheme_id": scheme_id,
        "scheme_name": scheme_name,
        "status": "Under Review",
        "date_applied": datetime.now().isoformat(),
        "estimated_remaining": "14 Days"
    }
    
    return jsonify({
        "success": True,
        "application_id": app_id,
        "status": "Under Review",
        "scheme_name": scheme_name
    })

@app.route('/api/status/<app_id>', methods=['GET'])
def get_status(app_id):
    if app_id in APPLICATIONS_DB:
        return jsonify({
            "success": True,
            "data": APPLICATIONS_DB[app_id]
        })
    else:
        return jsonify({"success": False, "message": "Application ID not found"}), 404

@app.route('/api/mandi-price', methods=['GET'])
def get_mandi_price():
    state = request.args.get('state', '')
    crop = request.args.get('crop', '')
    
    # MOCK / FALLBACK implementation for the data.gov.in API
    # Uses python-dotenv to keep key secure.
    
    DATA_GOV_API_KEY = os.getenv("DATA_GOV_API_KEY", "dummy-key-replace-me")
    
    # Agmarknet Daily Mandi Prices resource ID (example)
    # The actual resource ID changes, but this is a standard format for data.gov.in
    resource_id = "9ef84268-d588-965a-0f15-02df5952f4c2" 
    
    api_url = f"https://api.data.gov.in/resource/{resource_id}?api-key={DATA_GOV_API_KEY}&format=json&limit=1&filters[state]={state}&filters[commodity]={crop}"
    
    try:
        # We set a short timeout so the UI doesn't hang
        response = requests.get(api_url, timeout=3)
        if response.status_code == 200:
            data = response.json()
            if data and data.get('records') and len(data['records']) > 0:
                record = data['records'][0]
                price = record.get('modal_price', 'N/A')
                market = record.get('market', 'Unknown Market')
                return jsonify({
                    "success": True,
                    "message": f"Current modal mandi price for {crop.title()} in {state.title()} ({market}) is ₹{price} per quintal. Source: data.gov.in."
                })
    except Exception as e:
        print(f"API Call Failed: {e}")
        pass
        
    # Fallback if API fails (expected with dummy key)
    return jsonify({
        "success": False,
        "message": "Live market data currently unavailable."
    })


if __name__ == '__main__':
    app.run(debug=True, port=8000)
