import streamlit as st
from google import genai
import edge_tts, asyncio, sqlite3, os, requests, urllib.parse
import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS
from io import BytesIO
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Sanafilate Ultra v5.4", page_icon="⚡", layout="wide")

def init_db():
    conn = sqlite3.connect("sanafilate_ultra.db")
    conn.execute("CREATE TABLE IF NOT EXISTS campaigns (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, network TEXT, product_name TEXT, aff_link TEXT, content TEXT)")
    conn.commit()
    conn.close()

init_db()

def call_gemini(api_key, prompt):
    client = genai.Client(api_key=api_key.strip())
    models = [m.name.replace("models/", "") for m in client.models.list() if "gemini" in m.name and "flash" in m.name and "embedding" not in m.name]
    for m_name in list(dict.fromkeys(models + ["gemini-3.0-flash", "gemini-2.5-flash"])):
        try:
            return client.models.generate_content(model=m_name, contents=prompt).text
        except Exception as e:
            last_err = e
    raise last_err

def scrape_url(url):
    try:
        soup = BeautifulSoup(requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8).text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        text = "\n".join([p.get_text().strip() for p in soup.find_all(["p", "li", "h1", "h2"]) if len(p.get_text().strip()) > 20][:10])
        return title, text[:1500]
    except Exception:
        return "", ""

async def generate_voice(text, voice, out_file):
    await edge_tts.Communicate(text, voice).save(out_file)

def make_fallback_img(path, idx):
    colors = [(10, 25, 47), (25, 15, 55), (12, 40, 50)]
    img = Image.new("RGB", (720, 1280), colors[idx % 3])
    draw = ImageDraw.Draw(img)
    for r in range(60, 420, 45):
        draw.ellipse((360-r, 640-r, 360+r, 640+r), outline=(0, 212, 255), width=3)
    img.save(path, "JPEG")
    return path

def make_video(prompts, audio_path, out_mp4, ts):
    imgs = []
    for i, p in enumerate(prompts):
        path = f"outputs/s_{ts}_{i}.jpg"
        try:
            safe_p = urllib.parse.quote(p[:180], safe="")
            url = f"https://pollinations.ai{safe_p}?width=720&height=1280&nologo=true&seed={i+100}&model=flux"
            r = requests.get(url, timeout=30)
            if r.status_code == 200 and len(r.content) > 2000:
                Image.open(BytesIO(r.content)).convert("RGB").save(path, "JPEG")
                imgs.append(path)
                continue
        except Exception:
            pass
        imgs.append(make_fallback_img(path, i))
    aud = AudioFileClip(audio_path)
    dur = aud.duration / len(imgs)
    clips = [ImageClip(p).set_duration(dur).resize(lambda t: 1 + 0.04 * t) for p in imgs]
    vid = concatenate_videoclips(clips, method="compose").set_audio(aud)
    vid.write_videofile(out_mp4, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)
    aud.close()
    vid.close()
    return out_mp4

with st.sidebar:
    st.title("⚡ Sanafilate Ultra v5.4")
    api_key = st.text_input("Gemini API Key:", type="password")
    voice_opt = st.selectbox("Giọng đọc AI:", ["en-US-ChristopherNeural", "en-US-AriaNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "vi-VN-HoaiMyNeural"])
    webhook = st.text_input("Webhook (Make/n8n):", placeholder="https://...")

st.title("⚡ SANAFILATE ULTRA — Tự Động Dựng Video AI Miễn Phí")
t1, t2, t3 = st.tabs(["🚀 1-Click Video & Chiến Dịch", "🔥 AI Săn Ngách Hot", "📊 Kho Dữ Liệu"])

with t1:
    c1, c2 = st.columns([1, 1.1])
    with c1:
        net = st.selectbox("Mạng lưới:", ["PartnerStack / Impact (AI & SaaS)", "ClickBank / Digistore24", "Amazon Associates", "Shopee / TikTok Shop"])
        src_url = st.text_input("Link trang bán hàng gốc:", placeholder="https://...")
        prod = st.text_input("Tên sản phẩm:", placeholder="ElevenLabs AI...")
        notes = st.text_area("Điểm nhấn / Ưu đãi:", height=70)
        aff = st.text_input("Link Affiliate của bạn:", placeholder="https://...")
        col_a, col_b = st.columns(2)
        lang = col_a.selectbox("Ngôn ngữ:", ["English (US/Global)", "Vietnamese"])
        do_vid = col_b.checkbox("Tự vẽ 3 ảnh AI & dựng MP4", value=True)
        run = st.button("⚡ KÍCH HOẠT 1-CLICK", type="primary", use_container_width=True)

    with c2:
        if run:
            if not api_key or not aff or (not prod and not src_url):
                st.error("⚠️ Nhập đủ API Key, Link Affiliate và Tên sản phẩm (hoặc Link gốc)!")
            else:
                os.makedirs("outputs", exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                with st.status("🤖 Đang chạy dây chuyền AI...", expanded=True) as st_box:
                    try:
                        info = ""
                        if src_url:
                            t, b = scrape_url(src_url)
                            prod = prod or t
                            info = f"{t}\n{b}"
                        l_rule = "Write in persuasive American English." if "English" in lang else "Viết tiếng Việt tự nhiên."
                        prompt = f"Affiliate Marketer for {prod} ({net}). Info: {info}. Notes: {notes}. Link: {aff}. {l_rule} Output 5 sections: ### 1. SHORT SCRIPT (30s) ### 2. PURE VOICEOVER (Spoken text ONLY, no brackets) ### 3. SOCIAL POST (X, FB, Reddit with link) ### 4. YOUTUBE & PINTEREST SEO ### 5. THREE IMAGE PROMPTS (English ONLY: 3 cinematic 9:16 prompts separated by |, no text)"
                        res = call_gemini(api_key, prompt)

                        v_txt = "\n".join(res.split("### 2.")[1].split("### 3.")[0].strip().split("\n")[1:]) if "### 2." in res and "### 3." in res else prod
                        i_prompts = [f"Futuristic glowing {prod} interface on dark desk, neon blue lighting, 8k, vertical 9:16", f"Modern creator studio with AI hologram for {prod}, cinematic lighting, 8k", f"3D abstract glowing AI brain and soundwaves for {prod}, ultra sharp, 8k"]
                        if "### 5." in res:
                            pts = [x.strip() for x in " ".join(res.split("### 5.")[1].strip().split("\n")[1:]).split("|") if len(x.strip()) > 10]
                            if len(pts) >= 2: i_prompts = pts[:3]

                        aud_path = f"outputs/v_{ts}.mp3"
                        asyncio.run(generate_voice(v_txt.strip(), voice_opt, aud_path))
                        vid_path = make_video(i_prompts, aud_path, f"outputs/vid_{ts}.mp4", ts) if do_vid else None

                        if webhook:
                            try: requests.post(webhook, json={"product": prod, "link": aff, "content": res}, timeout=5)
                            except Exception: pass

                        conn = sqlite3.connect("sanafilate_ultra.db")
                        conn.execute("INSERT INTO campaigns (created_at, network, product_name, aff_link, content) VALUES (?, ?, ?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M"), net, prod, aff, res))
                        conn.commit()
                        conn.close()

                        st_box.update(label="✅ HOÀN TẤT 100%!", state="complete")
                        if vid_path and os.path.exists(vid_path):
                            st.video(vid_path)
                            with open(vid_path, "rb") as f: st.download_button("⬇️ TẢI VIDEO MP4", f, file_name=os.path.basename(vid_path), type="primary")
                        else:
                            st.audio(aud_path)
                            with open(aud_path, "rb") as f: st.download_button("⬇️ Tải Giọng Đọc MP3", f, file_name=os.path.basename(aud_path))
                        st.markdown(res)
                    except Exception as e:
                        st_box.update(label="❌ Lỗi", state="error")
                        st.error(f"Chi tiết: {e}")

with t2:
    q = st.text_input("Nhập lĩnh vực săn kèo:", placeholder="AI Video Tools, VPN, Crypto...")
    if st.button("🔍 QUÉT KÈO TIỀM NĂNG"):
        if api_key and q:
            with st.spinner("🤖 Đang quét..."):
                try: st.markdown(call_gemini(api_key, f"List 5 high-commission global affiliate products in '{q}' (Network, Commission %, Viral Hook). Answer in Vietnamese."))
                except Exception as e: st.error(f"Lỗi: {e}")
        else: st.warning("⚠️ Nhập API Key và lĩnh vực trước!")

with t3:
    conn = sqlite3.connect("sanafilate_ultra.db")
    st.dataframe(pd.read_sql_query("SELECT id, created_at AS 'Thời gian', network AS 'Mạng lưới', product_name AS 'Sản phẩm', aff_link AS 'Link' FROM campaigns ORDER BY id DESC", conn), use_container_width=True)
    conn.close()
