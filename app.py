import streamlit as st
from google import genai
from google.genai import types
import edge_tts
import asyncio
import sqlite3
import pandas as pd
from datetime import datetime
import os
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import numpy as np
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

# --- CẤU HÌNH HỆ THỐNG ULTRA ---
st.set_page_config(
    page_title="SANAFILATE ULTRA v4.0 - Autonomous Multi-Agent Engine",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DATABASE LƯU TRỮ ---
def init_db():
    conn = sqlite3.connect("sanafilate_ultra.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS campaigns
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  created_at TEXT,
                  network TEXT,
                  product_name TEXT,
                  aff_link TEXT,
                  trend_insight TEXT,
                  content TEXT)''')
    conn.commit()
    conn.close()

init_db()

# --- AGENT 1: QUÉT DỮ LIỆU & ĐỐI THỦ TỪ URL ---
def scrape_url(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        res = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        paragraphs = [p.get_text().strip() for p in soup.find_all(["p", "li", "h1", "h2"]) if len(p.get_text().strip()) > 25]
        return title, "\n".join(paragraphs[:18])[:3000]
    except Exception as e:
        return "", f"Scrape warning: {e}"

# --- AGENT 2: TẠO GIỌNG ĐỌC BẢN XỨ ---
async def generate_voice(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

# --- AGENT 3: CHÈN PHỤ ĐỀ LÊN ẢNH & DỰNG VIDEO ĐA CẢNH CHUYỂN ĐỘNG ---
def overlay_caption_on_image(img_path, caption_text, out_path):
    img = Image.open(img_path).convert("RGB")
    img = img.resize((720, 1280))
    draw = ImageDraw.Draw(img)
    
    # Vẽ dải tối ở giữa dưới để nổi chữ
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_ov = ImageDraw.Draw(overlay)
    draw_ov.rectangle([(40, 880), (680, 1120)], fill=(0, 0, 0, 165))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Chia dòng chữ ngắn gọn
    words = caption_text.split()
    lines, current_line = [], []
    for w in words:
        current_line.append(w)
        if len(" ".join(current_line)) > 26:
            lines.append(" ".join(current_line))
            current_line = []
    if current_line:
        lines.append(" ".join(current_line))
    final_text = "\n".join(lines[:4])

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except:
        font = ImageFont.load_default()

    draw.multiline_text((360, 1000), final_text, fill=(255, 230, 0), font=font, anchor="mm", align="center")
    img.save(out_path)

def build_dynamic_video(image_paths, captions, audio_path, output_video_path):
    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    num_scenes = len(image_paths)
    scene_duration = total_duration / num_scenes

    clips = []
    for idx, img_p in enumerate(image_paths):
        captioned_p = img_p.replace(".jpg", "_cap.jpg")
        cap_txt = captions[idx] if idx < len(captions) else ""
        overlay_caption_on_image(img_p, cap_txt, captioned_p)
        
        clip = ImageClip(captioned_p).set_duration(scene_duration)
        # Hiệu ứng Zoom mượt (Ken Burns Effect)
        clip = clip.resize(lambda t: 1 + 0.04 * (t / scene_duration))
        clips.append(clip)

    final_video = concatenate_videoclips(clips, method="compose").set_audio(audio_clip)
    final_video.write_videofile(output_video_path, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)
    audio_clip.close()
    final_video.close()

# --- AGENT 4: TẠO LANDING PAGE HTML ĐỘC LẬP (CHỐNG KHÓA LINK TRÊN MXH) ---
def generate_bridge_html(product_name, headline, bullet_points, aff_link):
    bullets_html = "".join([f"<li style='margin-bottom:10px;'>✅ {b}</li>" for b in bullet_points])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{product_name} - Official Review & Access</title>
<style>
body {{ font-family: Arial, sans-serif; background: #0f172a; color: #f8fafc; text-align: center; padding: 40px 20px; }}
.box {{ max-width: 600px; margin: auto; background: #1e293b; padding: 30px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }}
h1 {{ color: #38bdf8; font-size: 26px; }}
ul {{ text-align: left; font-size: 16px; line-height: 1.6; list-style: none; padding: 0; margin: 25px 0; }}
.btn {{ display: inline-block; background: linear-gradient(90deg, #f59e0b, #ef4444); color: white; padding: 18px 36px; font-size: 20px; font-weight: bold; text-decoration: none; border-radius: 50px; margin-top: 15px; }}
</style>
</head>
<body>
<div class="box">
<h1>{headline}</h1>
<ul>{bullets_html}</ul>
<a href="{aff_link}" class="btn">👉 CLAIM INSTANT ACCESS NOW</a>
<p style="font-size:12px; color:#94a3b8; margin-top:20px;">Affiliate Disclosure: We may receive a commission at no extra cost to you.</p>
</div>
</body>
</html>"""

# --- SIDEBAR ---
with st.sidebar:
    st.title("💎 SANAFILATE ULTRA")
    st.caption("v4.0 • Multi-Agent Autonomous Core")
    api_key = st.text_input("Gemini API Key (Bắt buộc):", type="password")
    
    st.divider()
    st.subheader("🎙️ Giọng đọc AI (Neural Voice)")
    voice_option = st.selectbox(
        "Giọng bản xứ:",
        [
            "en-US-ChristopherNeural (US Male - Tech/Authority)",
            "en-US-AriaNeural (US Female - Viral TikTok/Reels)",
            "en-US-JennyNeural (US Female - Lifestyle/Review)",
            "en-GB-RyanNeural (UK Male - Finance/High-Ticket)",
            "vi-VN-HoaiMyNeural (Tiếng Việt - Nữ)"
        ]
    )
    selected_voice = voice_option.split(" ")[0]
    
    st.divider()
    st.subheader("📡 Tự động hóa Đa Kênh")
    use_search = st.checkbox("Bật Google Search Live Trend (Dò từ khóa nóng)", value=True)
    render_video = st.checkbox("Tự vẽ 3 cảnh AI + Dựng Video MP4 có phụ đề", value=True)
    webhook_url = st.text_input("Make.com / n8n Webhook URL:", placeholder="https://make.com...")

# --- GIAO DIỆN CHÍNH ---
st.title("💎 SANAFILATE ULTRA v4.0 — Cỗ Máy Kiếm Tiền Affiliate Tự Động Tối Đa")
st.caption("Live Market Trend Agent • Multi-Scene Video Render • Anti-Ban Bridge Page • Omni-Channel Auto-Post")

tab1, tab2, tab3 = st.tabs(["⚡ 1-Click Ultra Pipeline", "🌐 Bridge Landing Page", "📊 Kho Chiến Dịch"])

with tab1:
    col1, col2 = st.columns([1, 1.15])
    
    with col1:
        st.subheader("1. Nạp Mục Tiêu Chiến Dịch")
        network = st.selectbox(
            "Mạng lưới Affiliate Quốc tế / VN:",
            [
                "PartnerStack / Impact (AI & SaaS - Hoa hồng USD định kỳ)",
                "ClickBank / Digistore24 (Sản phẩm số - Hoa hồng 50%-75%)",
                "Amazon Associates (Sản phẩm vật lý toàn cầu)",
                "Shopee / TikTok Shop / AccessTrade (Thị trường Việt Nam)"
            ]
        )
        source_url = st.text_input("Link sản phẩm gốc (AI tự đọc dữ liệu):", placeholder="Dán URL trang bán hàng hoặc trang chủ phần mềm...")
        product_name = st.text_input("Tên sản phẩm / Ngách:", placeholder="Ví dụ: Jasper AI, Midjourney, NordVPN, Sữa rửa mặt...")
        aff_link = st.text_input("Link Affiliate của bạn (Bắt buộc):", placeholder="https://...")
        output_lang = st.radio("Ngôn ngữ thị trường:", ["English (US/Global Market)", "Vietnamese (Việt Nam)"], horizontal=True)
        
        launch_btn = st.button("🚀 KÍCH HOẠT HỆ THỐNG ULTRA (1-CLICK)", type="primary", use_container_width=True)

    with col2:
        st.subheader("2. Trung Tâm Chỉ Huy Multi-Agent")
        if launch_btn:
            if not api_key:
                st.error("⚠️ Vui lòng nhập Gemini API Key ở thanh bên trái!")
            elif not aff_link or (not product_name and not source_url):
                st.warning("⚠️ Cần nhập Link Affiliate và Tên sản phẩm (hoặc Link gốc)!")
            else:
                os.makedirs("outputs", exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                with st.status("💎 Hệ thống Multi-Agent đang vận hành tự động...", expanded=True) as status:
                    try:
                        client = genai.Client(api_key=api_key)
                        
                        # AGENT 1: SCRAPER
                        scraped_text = ""
                        if source_url:
                            st.write("🕵️ **Agent 1 (Scraper):** Đang bóc tách dữ liệu từ trang bán hàng...")
                            s_title, s_body = scrape_url(source_url)
                            if not product_name and s_title:
                                product_name = s_title
                            scraped_text = f"Title: {s_title}\nContent: {s_body}"

                        # AGENT 2: LIVE TREND RESEARCHER (GOOGLE SEARCH)
                        trend_report = "Standard market positioning."
                        if use_search:
                            st.write("📈 **Agent 2 (Trend Hunter):** Đang quét Google Search tìm nỗi đau khách hàng & từ khóa nóng...")
                            try:
                                search_resp = client.models.generate_content(
                                    model="gemini-2.5-flash",
                                    contents=f"Find the top 3 current buyer pain points, trending angles, and viral hooks in 2026 for promoting: {product_name} ({network}). Keep it concise.",
