import streamlit as st
from google import genai
import edge_tts, asyncio, sqlite3, os, requests, re, textwrap, urllib.parse
import pandas as pd
from datetime import datetime
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont
if not hasattr(Image, "ANTIALIAS"): Image.ANTIALIAS = Image.LANCZOS
from io import BytesIO
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Sanafilate APEX OS", page_icon="👑", layout="wide")
conn = sqlite3.connect("sanafilate_apex.db", check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS campaigns (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, network TEXT, product_name TEXT, aff_link TEXT, content TEXT)")
conn.commit()

def call_gemini(api_key, prompt):
    client = genai.Client(api_key=api_key.strip())
    models = [m.name.replace("models/", "") for m in client.models.list() if "gemini" in m.name and "flash" in m.name and "embedding" not in m.name]
    for m_name in list(dict.fromkeys(models + ["gemini-3.0-flash", "gemini-2.5-flash"])):
        try: return client.models.generate_content(model=m_name, contents=prompt).text
        except Exception as e: last_err = e
    raise last_err

def scrape_and_capture(url):
    title, text, web_bg = "", "", None
    if not url or not url.startswith("http"): return title, text, web_bg
    try:
        soup = BeautifulSoup(requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8).text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        text = "\n".join([p.get_text().strip() for p in soup.find_all(["p", "li", "h1", "h2"]) if len(p.get_text().strip()) > 20][:10])[:1500]
    except Exception: pass
    try:
        r = requests.get(f"https://wordpress.com{urllib.parse.quote(url, safe='')}?w=1080&h=1920", timeout=15)
        if r.status_code == 200 and len(r.content) > 5000: web_bg = Image.open(BytesIO(r.content)).convert("RGB").resize((720, 1280))
    except Exception: pass
    return title, text, web_bg

async def generate_voice(text, voice, out_file):
    await edge_tts.Communicate(text, voice).save(out_file)

def get_font(size):
    for fp in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "arial.ttf"]:
        if os.path.exists(fp): return ImageFont.truetype(fp, size)
    return ImageFont.load_default()

def build_slide(text, title, idx, total, path, web_bg=None):
    palettes = [((10, 15, 35), (0, 229, 255)), ((28, 10, 48), (255, 64, 129)), ((8, 34, 38), (0, 230, 118)), ((32, 22, 12), (255, 171, 0))]
    bg, accent = palettes[idx % len(palettes)]
    img = Image.blend(web_bg, Image.new("RGB", (720, 1280), (10, 15, 28)), alpha=0.58) if (idx == 0 and web_bg) else Image.new("RGB", (720, 1280), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([25, 25, 695, 1255], outline=accent, width=4)
    draw.rectangle([55, 75, 665, 145], fill=accent)
    fh, fm, fc = get_font(26), get_font(44), get_font(25)
    ht = title[:34].upper()
    bh = draw.textbbox((0, 0), ht, font=fh)
    draw.text(((720 - (bh[2] - bh[0])) / 2, 95), ht, fill=(10, 10, 15), font=fh)
    lines = textwrap.wrap(text, width=23)
    sy = (1280 - len(lines) * 64) / 2
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=fm)
        x = (720 - (bb[2] - bb[0])) / 2
        draw.rectangle([x - 16, sy - 8, x + (bb[2] - bb[0]) + 16, sy + 52], fill=(8, 12, 22))
        draw.text((x, sy), ln, fill=(255, 255, 255), font=fm)
        sy += 66
    cta = "TAP LINK IN BIO TO TRY FREE"
    bc = draw.textbbox((0, 0), cta, font=fc)
    draw.text(((720 - (bc[2] - bc[0])) / 2, 1145), cta, fill=accent, font=fc)
    draw.rectangle([55, 1200, 665, 1214], fill=(40, 45, 60))
    draw.rectangle([55, 1200, 55 + int(610 * ((idx + 1) / max(1, total))), 1214], fill=accent)
    img.save(path, "JPEG", quality=92)
    return path

def render_mp4(v_txt, title, aud_p, out_mp4, ts, web_bg=None):
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', v_txt) if len(s.strip()) > 3] or [v_txt]
    slides = [build_slide(s, title, i, len(sents), f"outputs/sl_{ts}_{i}.jpg", web_bg) for i, s in enumerate(sents)]
    aud = AudioFileClip(aud_p)
    tot = sum(len(s) for s in sents) or 1
    clips = [ImageClip(p).set_duration(max(1.2, aud.duration * (len(sents[i]) / tot))).resize(lambda t: 1 + 0.03 * t) for i, p in enumerate(slides)]
    vid = concatenate_videoclips(clips, method="compose").set_audio(aud).set_duration(aud.duration)
    vid.write_videofile(out_mp4, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)
    aud.close()
    vid.close()
    return out_mp4

with st.sidebar:
    st.title("👑 Sanafilate APEX")
    st.caption("Autonomous AI Affiliate OS")
    api_key = st.text_input("Gemini API Key:", value=st.secrets.get("GEMINI_API_KEY", ""), type="password")
    voice_opt = st.selectbox("Giọng đọc Bản xứ:", ["en-US-AriaNeural", "en-US-ChristopherNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "vi-VN-HoaiMyNeural"])
    webhook = st.text_input("Auto-Post Webhook (Make/n8n):", placeholder="https://...")

st.title("👑 SANAFILATE APEX — Hệ Điều Hành Kiếm Tiền Affiliate Tự Động Tối Cao")
t1, t2, t3, t4 = st.tabs(["🚀 Sản Xuất Hàng Loạt", "🔥 AI Săn Kèo Hot", "💰 Tính Lợi Nhuận USD", "📊 Kho Dữ Liệu"])

with t1:
    c1, c2 = st.columns([1, 1.1])
    with c1:
        net = st.selectbox("Mạng lưới:", ["PartnerStack / Impact (AI & SaaS)", "ClickBank / Digistore24", "Amazon Associates", "Shopee / TikTok Shop"])
        src_url = st.text_input("Link trang bán hàng gốc (Tự chụp web & quét):", placeholder="https://elevenlabs.io")
        prod = st.text_input("Tên sản phẩm:", placeholder="ElevenLabs AI")
        notes = st.text_area("Điểm nhấn / Ưu đãi:", height=70)
        aff = st.text_input("Link Affiliate của bạn:", placeholder="https://elevenlabs.io...")
        ca, cb = st.columns(2)
        lang = ca.selectbox("Ngôn ngữ:", ["English (US/Global)", "Vietnamese"])
        batch = cb.selectbox("Số video xuất 1 lần:", [1, 2, 3])
        run = st.button("👑 KÍCH HOẠT HỆ THỐNG TỐI CAO", type="primary", use_container_width=True)
    with c2:
        if run:
            if not api_key or not aff or (not prod and not src_url): st.error("⚠️ Nhập đủ API Key, Link Affiliate và Tên sản phẩm (hoặc Link gốc)!")
            else:
                os.makedirs("outputs", exist_ok=True)
                with st.status("🤖 Đang vận hành dây chuyền APEX...", expanded=True) as box:
                    try:
                        t, b, web_bg = scrape_and_capture(src_url)
                        prod = prod or t
                        l_rule = "Write in persuasive American English." if "English" in lang else "Viết tiếng Việt tự nhiên."
                        angles = ["Hook: Secret AI tool saving 10h/week", "Hook: Faceless YouTube & passive income", "Hook: Limited deal comparison vs expensive tools"]
                        for i in range(batch):
                            ts = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{i}"
                            prompt = f"Affiliate Marketer for {prod} ({net}). Angle: {angles[i%3]}. Info: {t}\n{b}. Notes: {notes}. Link: {aff}. {l_rule} Output 4 sections: ### 1. SHORT SCRIPT (30s) ### 2. PURE VOICEOVER (Spoken text ONLY, short punchy sentences, no brackets) ### 3. SOCIAL POST (X, FB, Reddit with link) ### 4. YOUTUBE & PINTEREST SEO"
                            res = call_gemini(api_key, prompt)
                            v_txt = "\n".join(res.split("### 2.")[1].split("### 3.")[0].strip().split("\n")[1:]) if "### 2." in res and "### 3." in res else prod
                            aud_p = f"outputs/v_{ts}.mp3"
                            asyncio.run(generate_voice(v_txt.strip(), voice_opt, aud_p))
                            vid_p = render_mp4(v_txt.strip(), prod, aud_p, f"outputs/vid_{ts}.mp4", ts, web_bg)
                            if webhook:
                                try: requests.post(webhook, json={"num": i+1, "product": prod, "link": aff, "content": res}, timeout=5)
                                except Exception: pass
                            conn.execute("INSERT INTO campaigns (created_at, network, product_name, aff_link, content) VALUES (?, ?, ?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M"), net, f"{prod} (V{i+1})", aff, res))
                            conn.commit()
                            st.video(vid_p)
                            with open(vid_p, "rb") as f: st.download_button(f"⬇️ TẢI VIDEO #{i+1} (.MP4)", f, file_name=os.path.basename(vid_p), type="primary", key=f"dl_{ts}")
                            with st.expander(f"📋 Kịch bản & SEO Video #{i+1}", expanded=(i==0)): st.markdown(res)
                        box.update(label="✅ HOÀN TẤT 100%!", state="complete")
                    except Exception as e:
                        box.update(label="❌ Lỗi", state="error")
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
    col_r1, col_r2, col_r3 = st.columns(3)
    price = col_r1.number_input("Giá gói sản phẩm ($ USD):", value=22.0)
    comm = col_r2.slider("Tỷ lệ hoa hồng (%):", 5, 80, 22)
    sales = col_r3.number_input("Số khách mua mới / tháng:", value=30)
    monthly_usd = price * (comm / 100) * sales
    st.metric("Thu nhập thụ động mỗi tháng (USD)", f"${monthly_usd:,.2f} / tháng", f"~ {monthly_usd * 25400:,.0f} VNĐ / tháng")
st.info(f"Nếu duy trì 6 tháng với hoa hồng định kỳ (Recurring), thu nhập cộng dồn đạt ${monthly_usd * 6:,.2f} USD/tháng (~ {monthly_usd * 6 * 25400:,.0f} VNĐ).")
with t4:
    st.dataframe(pd.read_sql_query("SELECT id, created_at AS 'Thời gian', network AS 'Mạng lưới', product_name AS 'Sản phẩm', aff_link AS 'Link' FROM campaigns ORDER BY id DESC", conn), use_container_width=True)
