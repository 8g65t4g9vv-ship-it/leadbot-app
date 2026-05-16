import streamlit as st
import os
import json
import requests
from openai import OpenAI

# --- 1. CONFIGURATION ---

# We now pull these from Streamlit's secure secrets vault!
os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
client = OpenAI()
ZAPIER_WEBHOOK_URL = st.secrets["ZAPIER_WEBHOOK_URL"]
# --- 2. THE ENRICHMENT ENGINE ---
def get_enriched_data(email):
    """
    In a production app, this function would ping the Clearbit or Apollo API.
    For this MVP, we are simulating the API response based on the email domain.
    """
    if not email or "@" not in email:
        return {"company": "Unknown", "title": "Unknown", "industry": "Unknown"}
        
    domain = email.split('@')[-1].lower()
    
    if "cmu.edu" in domain:
        return {"company": "Carnegie Mellon University", "title": "Student/Faculty", "industry": "Higher Education"}
    elif "gmail.com" in domain or "yahoo.com" in domain:
        return {"company": "Independent Professional", "title": "Consultant", "industry": "Services"}
    elif "highlevel.com" in domain:
        return {"company": "HighLevel", "title": "Software Executive", "industry": "SaaS CRM"}
    else:
        # Default fallback that guesses the company name from the domain
        company_guess = domain.split('.')[0].capitalize()
        return {"company": company_guess, "title": "Director", "industry": "Technology"}

# --- 3. UI DASHBOARD ---
st.title("🚀 LeadBot Dashboard (Enrichment Edition)")
st.write("Turn messy networking notes into structured, enriched CRM data instantly.")

user_notes = st.text_area("Who did you just meet? (List as many as you want)")

# --- 4. THE AI ENGINE ---
if st.button("Process Leads"):
    if user_notes:
        with st.spinner("Extracting data, enriching profiles, and updating CRM..."):
            try:
                response = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=[
                        {
                            "role": "system", 
                            "content": "You are a batch lead extraction tool. Extract ALL contacts' names, emails, and specific sources. You MUST respond ONLY in valid JSON format. Format: {\"leads\": [{\"name\": \"\", \"email\": \"\", \"source\": \"\"}]}"
                        },
                        {"role": "user", "content": user_notes}
                    ],
                    response_format={ "type": "json_object" }
                )
                
                ai_output = response.choices[0].message.content
                json_data = json.loads(ai_output)
                leads_list = json_data.get("leads", [])
                
                if not leads_list:
                    st.warning("No leads found in that text. Try again!")
                else:
                    st.info(f"Found {len(leads_list)} leads. Running enrichment API...")
                    
                    for lead in leads_list:
                        # 🧠 THE MAGIC: Intercept the lead and enrich it!
                        extra_data = get_enriched_data(lead.get("email", ""))
                        lead.update(extra_data) # This merges the new data into the lead package
                        
                        # Send the SUPER-PROFILE to Zapier
                        zapier_response = requests.post(ZAPIER_WEBHOOK_URL, json=lead)
                        
                        if zapier_response.status_code == 200:
                            st.success(f"✅ Added {lead.get('name', 'Unknown')} from {lead.get('company')} to CRM.")
                        else:
                            st.error(f"❌ Failed to send {lead.get('name', 'Unknown')} to Zapier.")
                    
                    # Show the final enriched data package
                    st.json(json_data)
                    
            except Exception as e:
                st.error(f"Something went wrong: {e}")
    else:
        st.warning("Please enter some notes first.")