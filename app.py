import streamlit as st
from google import genai
import edge_tts
import asyncio
import sqlite3
import pandas as pd
from datetime import datetime
import os

# --- PAGE CONFIG ---
st.set_page_config(page_title="Sanafilate Global AI - International Affiliate", page_icon="🌎", layout="wide")

# --- DATABASE INIT ---
def init_db():
    conn = sqlite3.connect("sanafilate_global.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS campaigns
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  created_at TEXT,
                  network TEXT,
                  niche TEXT,
                  product_name TEXT,
                  aff_link TEXT,
                  content TEXT)''')
    conn.commit()
    conn.close()

init_db()

# --- AI VOICE GENERATOR (EDGE-TTS) ---
async def generate_voice(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# --- SIDEBAR CONFIG ---
with st.sidebar:
    st.title("🌎 Sanafilate Global")
    api_key = st.text_input("Gemini API Key:", type="password", help="Get free key at https://google.com")
    
    st.divider()
    st.subheader("🎙️ AI Voiceover Settings")
    voice_option = st.selectbox(
        "Select Native Accent:",
        [
            "en-US-ChristopherNeural (US Male - Authority/Tech)",
            "en-US-JennyNeural (US Female - Friendly/Lifestyle)",
            "en-US-AriaNeural (US Female - High Energy/TikTok)",
            "en-GB-RyanNeural (UK Male - Documentary/Finance)",
            "vi-VN-HoaiMyNeural (Vietnamese - Female)"
        ]
    )
    selected_voice = voice_option.split(" ")[0]
    
    st.divider()
    st.markdown("### 💡 Top Global Networks")
    st.caption("• **PartnerStack / Impact:** Recurring USD commissions on AI & SaaS tools.\n• **ClickBank / Digistore24:** 50%-75% commission on Digital Products.\n• **Amazon Associates:** High conversion on physical tech & home gadgets.")

# --- MAIN UI ---
st.title("🌎 SANAFILATE GLOBAL — 1-Click International Affiliate Engine")
st.caption("Automated English Content • Native US/UK AI Voiceover • Multi-Network Campaign Manager")

tab1, tab2 = st.tabs(["⚡ 1-Click Global Campaign", "📊 Campaign Vault & Links"])

with tab1:
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("1. Product & Global Network Setup")
        network = st.selectbox(
            "Affiliate Network:",
            [
                "PartnerStack / Impact (AI Tools & SaaS - Recurring)",
                "ClickBank / Digistore24 (Digital Products & Courses)",
                "Amazon Associates (Physical Products)",
                "CJ Affiliate / ShareASale (E-commerce & Travel)",
                "Other Global Program"
            ]
        )
        niche = st.selectbox(
            "Target Niche:",
            ["AI & Productivity Software", "Make Money Online / Finance", "Health & Fitness", "Tech Gadgets & Home", "Travel & Lifestyle"]
        )
        product_name = st.text_input("Product Name:", placeholder="e.g., Jasper AI, NordVPN, Sony WH-1000XM5...")
        product_desc = st.text_area(
            "Key Benefits / Pain Points Solved / Offer:", 
            placeholder="e.g., Saves 10 hours/week writing content, 7-day free trial, 30% discount via link...",
            height=120
        )
        aff_link = st.text_input("Your Affiliate Link:", placeholder="https://...")
        output_lang = st.radio("Output Language:", ["English (US/Global Market)", "Vietnamese (Thị trường Việt Nam)"], horizontal=True)
        
        run_btn = st.button("🚀 GENERATE GLOBAL CAMPAIGN (1-CLICK)", type="primary", use_container_width=True)

    with col2:
        st.subheader("2. Automated Assets Output")
        if run_btn:
            if not api_key:
                st.error("⚠️ Please enter your Gemini API Key in the left sidebar!")
            elif not product_name or not aff_link:
                st.warning("⚠️ Please fill in both Product Name and Affiliate Link!")
            else:
                with st.spinner("🤖 Generating high-converting global assets & native voiceover..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        lang_instruction = "Write entirely in natural, persuasive American English (US market style)." if "English" in output_lang else "Viết hoàn toàn bằng tiếng Việt tự nhiên, thu hút."
                        
                        prompt = f"""
                        You are a top-performing International Affiliate Marketer generating $50k/month. Create a complete, high-converting promotional kit for:
                        - Network: {network}
                        - Niche: {niche}
                        - Product: {product_name}
                        - Key Benefits/Offer: {product_desc}
                        - Affiliate Link: {aff_link}

                        {lang_instruction}
                        Output strictly in these 4 structured sections:

                        ### 1. VIRAL SHORT VIDEO SCRIPT (YouTube Shorts / TikTok US / Reels - 35 seconds)
                        (Include a scroll-stopping 3-second hook, problem-agitation-solution body, and clear CTA pointing to bio/description link)

                        ### 2. PURE VOICEOVER SCRIPT (Clean spoken text ONLY for AI Text-to-Speech, no visual cues, no brackets, no emojis)

                        ### 3. X (TWITTER) THREAD / REDDIT / FACEBOOK VALUE POST
                        (Value-first storytelling post that naturally recommends the product and includes the affiliate link)

                        ### 4. PINTEREST PIN & YOUTUBE SEO METADATA
                        (High-CTR Title, SEO Description with keywords, and 10 high-traffic hashtags)
                        """
                        
                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=prompt,
                        )
                        result_text = response.text

                        # Extract clean voiceover script
                        voice_script = result_text
                        if "### 2." in result_text and "### 3." in result_text:
                            voice_script = result_text.split("### 2.")[1].split("### 3.")[0]
                            lines = voice_script.strip().split("\n")
                            if len(lines) > 1:
                                voice_script = "\n".join(lines[1:])

                        os.makedirs("outputs", exist_ok=True)
                        audio_path = f"outputs/global_voice_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3"
                        asyncio.run(generate_voice(voice_script.strip(), selected_voice, audio_path))

                        # Save to SQLite
                        conn = sqlite3.connect("sanafilate_global.db")
                        c = conn.cursor()
                        c.execute("INSERT INTO campaigns (created_at, network, niche, product_name, aff_link, content) VALUES (?, ?, ?, ?, ?, ?)",
                                  (datetime.now().strftime("%Y-%m-%d %H:%M"), network, niche, product_name, aff_link, result_text))
                        conn.commit()
                        conn.close()

                        st.success("✅ Global Campaign Ready! Script + Native Voiceover generated.")
                        st.audio(audio_path, format="audio/mp3")
                        with open(audio_path, "rb") as f:
                            st.download_button("⬇️ Download Voiceover (.MP3)", f, file_name=os.path.basename(audio_path))
                        
                        st.markdown(result_text)

                    except Exception as e:
                        st.error(f"❌ Error: {e}")

with tab2:
    st.subheader("📁 Saved Global Campaigns")
    conn = sqlite3.connect("sanafilate_global.db")
    df = pd.read_sql_query("SELECT id, created_at AS 'Date', network AS 'Network', niche AS 'Niche', product_name AS 'Product', aff_link AS 'Affiliate Link' FROM campaigns ORDER BY id DESC", conn)
    conn.close()
    
    if not df.empty:
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No campaigns yet. Go to Tab 1 to launch your first global campaign!")
