import streamlit as st
import requests
from bs4 import BeautifulSoup
from langdetect import detect
from google import genai

# 1. Initialize Session State
# We provide a solid default list in case the dynamic fetch isn't used
if "available_models" not in st.session_state:
    st.session_state.available_models = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"]

st.set_page_config(page_title="WMF Hotspot Gen", layout="wide")

# Function to fetch models correctly using the new SDK attributes
def update_models():
    if not api_key:
        st.sidebar.error("Please enter an API Key first!")
        return
    
    try:
        client = genai.Client(api_key=api_key)
        model_list = []
        
        # client.models.list() returns an iterator of Model objects
        for m in client.models.list():
            # Correct attribute name in the new SDK: supported_generation_methods
            # It usually contains strings like 'generateContent'
            if hasattr(m, 'supported_generation_methods'):
                if 'generateContent' in m.supported_generation_methods:
                    # Clean the name (remove 'models/' prefix)
                    clean_name = m.name.replace("models/", "")
                    model_list.append(clean_name)
            else:
                # Fallback: if attribute missing, just take the name if it's a Gemini model
                if "gemini" in m.name.lower():
                    model_list.append(m.name.replace("models/", ""))
        
        if model_list:
            # Update session state and sort alphabetically
            st.session_state.available_models = sorted(list(set(model_list)))
            st.sidebar.success(f"Fetched {len(model_list)} models!")
        else:
            st.sidebar.warning("No compatible models found. Using defaults.")

    except Exception as e:
        st.sidebar.error(f"Failed to fetch models: {e}")

# --------- SIDEBAR ---------
with st.sidebar:
    st.header("1. API Setup")
    api_key = st.text_input("Gemini API Key", type="password")
    
    st.button("🔄 Fetch/Update Models", on_click=update_models)

    model_choice = st.selectbox(
        "Choose Gemini model",
        options=st.session_state.available_models,
        help="If your model isn't listed, enter your key and click Update."
    )

    st.header("2. Input")
    product_url = st.text_input("Product Page URL")
    run = st.button("Generate Hotspot Texts")

# --------- MAIN LOGIC ---------
st.title("WMF Product Hotspot Text Generator")

if run:
    if not (product_url and api_key):
        st.error("Missing URL or API Key")
        st.stop()

    client = genai.Client(api_key=api_key)

    st.info("Extracting product data...")
    try:
        res = requests.get(product_url, headers={"User-Agent": "Mozilla/5.0"})
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        # Extract text and limit to 10k chars to stay safe with tokens
        content = soup.get_text(separator=" ", strip=True)[:10000]
    except Exception as e:
        st.error(f"Web error: {e}")
        st.stop()

    st.info(f"Generating with {model_choice}...")
    try:
        # Prompt logic
        prompt = f"Analyze this WMF product content and create 6 marketing hotspot titles (max 50 chars) and descriptions (max 200 chars). Use the language of the page: {content}"
        
        response = client.models.generate_content(
            model=model_choice, 
            contents=prompt
        )
        
        st.subheader("Generated Texts")
        st.markdown(response.text)
    except Exception as e:
        st.error(f"Generation failed: {e}")
