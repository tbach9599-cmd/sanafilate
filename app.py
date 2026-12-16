import streamlit as st
from google import genai
from google.genai import types
import edge_tts, asyncio, sqlite3, os, requests
import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from PIL import Image
from io import BytesIO
from moviepy.editor import ImageClip, AudioFileClip

st.set_page_config(page_title="Sanafilate Ultra", page_icon="⚡", layout="wide")

def init_db():
    conn = sqlite3.connect("sanafilate_ultra.db")
    conn.execute('''CREATE TABLE IF NOT EXISTS campaigns
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, network TEXT, product_name TEXT, aff_link TEXT, content TEXT)''')
    conn.commit()
    conn.close()

init_db()

def call_gemini(api_key, prompt):
    client = genai.Client(api_key=api_key.strip())
    available_models = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name and "embedding" not in name and "vision" not in name:
                available_models.append(name)
    except Exception:
        pass
    
    candidates = available_models + ["gemini-3.0-flash", "gemini-3-flash-preview", "gemini-2.5-flash"]
    seen = set()
    unique_candidates = [x for x in candidates if not (x in seen or seen.add(x))]
    
    errors = []
    for model_name in unique_candidates:
        try:
            return client.models.generate_content(model=model_name, contents=prompt).text
        except Exception as e:
            errors.append(f"{model_name}: {e}")
    raise Exception(" | ".join(errors[:2]))

def scrape_url(url):
    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        paragraphs = [p.get_text().strip() for p in soup.find_all(["p", "li", "h1", "h2"]) if len(p.get_text().strip()) > 20]
        return title, "\n".join(paragraphs[:12])[:2000]
    except Exception:
        return "", ""

async def generate_voice(text, voice, output_file):
    await edge_tts.Communicate(text, voice).save(output_file)

def create_short_video(image_path, audio_path, output_video_path):
    audio_clip = AudioFileClip(audio_path)
    video = ImageClip(image_path).set_duration(audio_clip.duration).set_audio(audio_clip)
    video.write_videofile(output_video_path, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)
    audio_clip.close()
    video.close()

with st.sidebar:
    st.title("⚡ Sanafilate Ultra")
    api_key = st.text_input("Gemini API Key:", type="password")
    voice_option = st.selectbox("Giọng đọc AI:", ["en-US-ChristopherNeural", "en-US-AriaNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "vi-VN-HoaiMyNeural"])
    webhook_url = st.text_input("Make.com / n8n Webhook:", placeholder="https://...")

st.title("⚡ SANAFILATE ULTRA — Autonomous AI Affiliate")
tab1, tab2, tab3 = st.tabs(["🚀 1-Click Chiến Dịch", "🔥 AI Săn Ngách Hot", "📊 Kho Dữ Liệu"])

with tab1:
    col1, col2 = st.columns([1, 1.1])
    with col1:
        network = st.selectbox("Mạng lưới:", ["PartnerStack / Impact (AI & SaaS)", "ClickBank / Digistore24 (Digital)", "Amazon Associates", "Shopee / TikTok Shop"])
        source_url = st.text_input("Link trang bán hàng gốc (Tự quét):", placeholder="https://...")
        product_name = st.text_input("Tên sản phẩm:", placeholder="Ví dụ: ElevenLabs AI, NordVPN...")
        extra_notes = st.text_area("Điểm nhấn / Ưu đãi:", height=80)
        aff_link = st.text_input("Link Affiliate của bạn (Bắt buộc):", placeholder="https://...")
        c1, c2 = st.columns(2)
        output_lang = c1.selectbox("Ngôn ngữ:", ["English (US/Global)", "Vietnamese"])
        auto_video = c2.checkbox("Vẽ ảnh AI & dựng MP4", value=True)
        run_btn = st.button("⚡ KÍCH HOẠT 1-CLICK", type="primary", use_container_width=True)

    with col2:
        if run_btn:
            if not api_key or not aff_link or (not product_name and not source_url):
                st.error("⚠️ Vui lòng nhập đủ API Key, Link Affiliate và Tên sản phẩm (hoặc Link gốc)!")
            else:
                os.makedirs("outputs", exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                with st.status("🤖 Đang chạy dây chuyền AI...", expanded=True) as status:
                    try:
                        scraped_info = ""
                        if source_url:
                            s_title, s_body = scrape_url(source_url)
                            if not product_name and s_title:
                                product_name = s_title
                            scraped_info = f"Title: {s_title}\nDetails: {s_body}"

                        lang_rule = "Write in persuasive American English." if "English" in output_lang else "Viết bằng tiếng Việt tự nhiên."
                        prompt = f"Act as an elite Affiliate Marketer. Product: {product_name} | Network: {network} | Notes: {extra_notes} | Info: {scraped_info} | Link: {aff_link}. {lang_rule}. Output strictly in 5 sections: ### 1. VIRAL SHORT VIDEO SCRIPT (30s) ### 2. PURE VOICEOVER TEXT (Spoken words ONLY, no brackets) ### 3. SOCIAL POST (X, Facebook, Reddit with link) ### 4. YOUTUBE & PINTEREST SEO ### 5. IMAGE PROMPT (In English ONLY: 9:16 vertical product photo, no text)"
                        result_text = call_gemini(api_key, prompt)

                        voice_script = product_name
                        if "### 2." in result_text and "### 3." in result_text:
                            raw_v = result_text.split("### 2.")[1].split("### 3.")[0].strip().split("\n")
                            voice_script = "\n".join(raw_v[1:]) if len(raw_v) > 1 else raw_v[0]

                        img_prompt = f"Commercial product photo of {product_name}, studio lighting, 8k, vertical 9:16, no text"
                        if "### 5." in result_text:
                            raw_i = result_text.split("### 5.")[1].strip().split("\n")
                            img_prompt = "\n".join(raw_i[1:]) if len(raw_i) > 1 else raw_i[0]

                        audio_path = f"outputs/voice_{ts}.mp3"
                        asyncio.run(generate_voice(voice_script.strip(), voice_option, audio_path))

                        video_path, img_path = None, None
                        if auto_video:
                            try:
                                client = genai.Client(api_key=api_key.strip())
                                img_res = client.models.generate_images(model="imagen-3.0-generate-002", prompt=img_prompt.strip(), config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio="9:16", output_mime_type="image/jpeg"))
                                for g_img in img_res.generated_images:
                                    img_path = f"outputs/img_{ts}.jpg"
                                    Image.open(BytesIO(g_img.image.image_bytes)).save(img_path)
                                    break
                                if img_path and os.path.exists(img_path):
                                    video_path = f"outputs/video_{ts}.mp4"
                                    create_short_video(img_path, audio_path, video_path)
                            except Exception as ve:
                                st.warning(f"⚠️ Bỏ qua video tự động: {ve}")

                        if webhook_url:
                            try:
                                requests.post(webhook_url, json={"product": product_name, "link": aff_link, "content": result_text}, timeout=5)
                            except Exception:
                                pass

                        conn = sqlite3.connect("sanafilate_ultra.db")
                        conn.execute("INSERT INTO campaigns (created_at, network, product_name, aff_link, content) VALUES (?, ?, ?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M"), network, product_name, aff_link, result_text))
                        conn.commit()
                        conn.close()

                        status.update(label="✅ HOÀN TẤT 100%!", state="complete")
                        if video_path and os.path.exists(video_path):
                            st.video(video_path)
                            with open(video_path, "rb") as vf:
                                st.download_button("⬇️ TẢI VIDEO MP4", vf, file_name=os.path.basename(video_path), type="primary")
                        else:
                            st.audio(audio_path, format="audio/mp3")
                            with open(audio_path, "rb") as af:
                                st.download_button("⬇️ Tải Giọng Đọc MP3", af, file_name=os.path.basename(audio_path))
                        st.markdown(result_text)
                    except Exception as e:
                        status.update(label="❌ Lỗi hệ thống", state="error")
                        st.error(f"Chi tiết: {e}")

with tab2:
    niche_query = st.text_input("Nhập lĩnh vực muốn săn kèo:", placeholder="AI Video Tools, Giảm cân, Crypto...")
    if st.button("🔍 QUÉT KÈO TIỀM NĂNG"):
        if api_key and niche_query:
            with st.spinner("🤖 AI đang phân tích ngách và tìm sản phẩm hoa hồng cao..."):
                try:
                    res_text = call_gemini(api_key, f"List 5 high-commission global affiliate products in '{niche_query}' (Network, Commission %, Viral Hook). Answer in Vietnamese.")
                    st.markdown(res_text)
                except Exception as e:
                    st.error(f"❌ Lỗi API: {e}")
        else:
            st.warning("⚠️ Nhập API Key và lĩnh vực trước!")

with tab3:
    conn = sqlite3.connect("sanafilate_ultra.db")
    df = pd.read_sql_query("SELECT id, created_at AS 'Thời gian', network AS 'Mạng lưới', product_name AS 'Sản phẩm', aff_link AS 'Link' FROM campaigns ORDER BY id DESC", conn)
    conn.close()
    st.dataframe(df, use_container_width=True)
