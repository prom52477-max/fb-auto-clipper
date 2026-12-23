"""
YouTube Feed Fetcher & AI Viral Highlight Analyzer (yt-dlp + Gemini API)
========================================================================
- Fetches latest videos from YouTube channel RSS feeds (no quota needed)
- Extracts subtitles / transcripts via yt-dlp
- Asks Gemini to find the funniest / most dramatic 30-55s highlight and write
  a punchy Thai top title (1-2 lines), Facebook caption, and Thai hashtags.
"""

import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


def search_youtube_with_ytdlp(query: str, limit: int = 5) -> list[dict]:
    """Search YouTube for trending/news/funny videos using yt-dlp (zero YouTube API quota)."""
    proc = subprocess.run(
        [
            "yt-dlp",
            "--flat-playlist",
            "--dump-json",
            "--no-warnings",
            f"ytsearch{limit}:{query.strip()}",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    videos = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        item = json.loads(line)
        vid = item.get("id")
        dur = item.get("duration") or 0
        # Keep normal videos (1 min to 90 min; skip 10s shorts or 5-hour livestreams)
        if vid and (dur == 0 or 60 <= dur <= 5400):
            videos.append(
                {
                    "video_id": vid,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": (item.get("title") or "").strip(),
                    "channel": (item.get("channel") or item.get("uploader") or "").strip(),
                }
            )
    return videos


def fetch_channel_latest_videos(channel_id: str, limit: int = 3) -> list[dict]:
    """Fetch latest videos from a YouTube channel via public Atom RSS feed."""
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id.strip())}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_bytes = resp.read()

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }
    root = ET.fromstring(xml_bytes)
    videos = []
    for entry in root.findall("atom:entry", ns)[:limit]:
        vid_el = entry.find("yt:videoId", ns)
        title_el = entry.find("atom:title", ns)
        author_el = entry.find("atom:author/atom:name", ns)
        if vid_el is not None and title_el is not None:
            vid = vid_el.text.strip()
            videos.append(
                {
                    "video_id": vid,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": (title_el.text or "").strip(),
                    "channel": (author_el.text or "").strip() if author_el is not None else "",
                }
            )
    return videos


def download_video_and_subs(video_url: str, work_dir: str) -> tuple[str, str, dict]:
    """Download video (<=1080p MP4) and Thai/English subtitles via yt-dlp."""
    os.makedirs(work_dir, exist_ok=True)
    out_tmpl = os.path.join(work_dir, "%(id)s.%(ext)s")

    # Fetch metadata JSON first
    meta_proc = subprocess.run(
        ["yt-dlp", "--dump-single-json", "--no-playlist", video_url],
        check=True,
        capture_output=True,
        text=True,
    )
    meta = json.loads(meta_proc.stdout)
    vid = meta["id"]

    # Download video + auto/manual Thai or English VTT subtitles
    subprocess.run(
        [
            "yt-dlp",
            "--no-playlist",
            "-f",
            "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
            "--merge-output-format",
            "mp4",
            "--write-sub",
            "--write-auto-sub",
            "--sub-langs",
            "th,en",
            "--sub-format",
            "vtt",
            "-o",
            out_tmpl,
            video_url,
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    video_path = os.path.join(work_dir, f"{vid}.mp4")
    transcript_text = ""
    for lang in ("th", "en"):
        sub_path = os.path.join(work_dir, f"{vid}.{lang}.vtt")
        if os.path.exists(sub_path):
            transcript_text = parse_vtt_to_timestamped_text(sub_path)
            break

    return video_path, transcript_text, meta


def parse_vtt_to_timestamped_text(vtt_path: str, max_chars: int = 12000) -> str:
    """Convert VTT subtitles into compact '[MM:SS] text' lines for LLM analysis."""
    with open(vtt_path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()

    blocks = re.split(r"\n\s*\n", raw)
    lines = []
    seen = set()
    for blk in blocks:
        m = re.search(r"(\d{2}:\d{2}:\d{2})\.\d+\s*-->", blk)
        if not m:
            continue
        ts = m.group(1)
        body = re.sub(r"<[^>]+>", "", blk.split("-->", 1)[-1])
        body = re.sub(r"^\s*\d{2}:\d{2}:\d{2}\.\d+.*$", "", body, flags=re.MULTILINE)
        text = " ".join(body.split()).strip()
        if text and text not in seen:
            seen.add(text)
            lines.append(f"[{ts}] {text}")
    joined = "\n".join(lines)
    return joined[:max_chars]


def format_mmss(sec: float) -> str:
    total = max(0, int(round(sec)))
    m, s = divmod(total, 60)
    return f"{m:02d}:{s:02d}"


def render_shots_markdown(shots: list[dict], video_url: str, video_title: str, channel_name: str) -> str:
    """Format selected shots into the exact Markdown structure requested by the user."""
    blocks = []
    base_url = video_url.split("&t=")[0]
    sep = "&" if "?" in base_url else "?"
    for idx, sh in enumerate(shots, start=1):
        start_s = int(round(sh["start_sec"]))
        end_s = int(round(sh["end_sec"]))
        dur = max(1, end_s - start_s)
        link_t = f"{base_url}{sep}t={start_s}s"
        tags = " ".join(sh.get("hashtags", []))
        blocks.append(
            f"### **ช็อตที่ {idx}: {sh.get('summary', sh.get('top_title', ''))}**\n"
            f"* **ที่มาของคลิป:** {video_title} ({channel_name})\n"
            f"* **ช่วงเวลา:** {format_mmss(start_s)} – {format_mmss(end_s)} (ความยาว {dur} วินาที)\n"
            f"* **ลิงก์เปิดวิดีโอ:** {link_t}\n"
            f"* **ประโยคเปิด–ปิด (แบบฟังแล้วถึงอ๋อทันที):**\n"
            f"  * *ประโยคเปิด:* \"{sh.get('opening_quote', '')}\"\n"
            f"  * *ประโยคปิด:* \"{sh.get('closing_quote', '')}\"\n"
            f"* **หัวคลิปสั้น (Hook Headline):** *\"{sh.get('top_title', '')}\"*\n"
            f"* **แคปชั่น:**\n"
            f"  {sh.get('caption', '')}\n"
            f"* **แฮชแท็ก:**\n"
            f"  {tags}\n"
        )
    return "\n".join(blocks)


def analyze_highlights_with_gemini(
    video_title: str,
    channel_name: str,
    duration_sec: float,
    transcript: str,
    api_key: str,
    model: str = "gemini-2.5-flash",
    num_shots: int = 5,
) -> list[dict]:
    """Select complete, neutral 15–20 second clips and prepare Thai editorial copy."""
    clean_ch = re.sub(r"\s+", "", channel_name) or "YouTube"

    if not api_key or api_key == "your_gemini_api_key_here":
        # Safe offline fallback (up to 20s) when GEMINI_API_KEY is not set yet
        start = min(10.0, max(0.0, duration_sec * 0.1))
        if duration_sec - start < 15.0:
            return []
        end = min(duration_sec, start + 20.0)
        return [
            {
                "summary": video_title[:50] or "ช็อตเด็ดประจำคลิป",
                "start_sec": round(start, 1),
                "end_sec": round(end, 1),
                "opening_quote": "(ตั้งค่า GEMINI_API_KEY ใน .env เพื่อถอดประโยคเปิดจากคำบรรยายจริง)",
                "closing_quote": "(ตั้งค่า GEMINI_API_KEY ใน .env เพื่อถอดประโยคปิดจากคำบรรยายจริง)",
                "top_title": video_title[:36] or "ช็อตเด็ดต้องดู!",
                "caption": f"คลิปจากรายการ {channel_name or 'YouTube'} ประเด็น: {video_title}",
                "hashtags": [f"#ที่มาจาก{clean_ch}", "#ข่าว", "#สรุปประเด็น", "#Reelsไทย"],
            }
        ]

    prompt = f"""ทำหน้าที่เป็น "นักวิจัยคอนเทนต์ไวรัลและบรรณาธิการตัดต่อคลิปสั้น (Viral Short-Form Content Analyst & Editor)"

วิเคราะห์คลิป YouTube ต่อไปนี้แล้วคัดเลือกช่วงข่าวที่มีบริบทครบ จำนวนสูงสุด {num_shots} ช่วง (หากคลิปสั้นให้คัดเท่าที่ทำได้จริงโดยไม่ซ้ำช่วงเวลากัน):

ชื่อคลิปเต็ม: {video_title}
ชื่อช่อง YouTube: {channel_name}
ความยาวทั้งหมด: {int(duration_sec)} วินาที
คำบรรยายจริงพร้อมเวลา:
{transcript if transcript else "(ไม่มีคำบรรยาย)"}

กติกาเหล็กที่ต้องทำตามอย่างเคร่งครัด:
1. ความยาวคลิป: แต่ละช่วงยาว 15–20 วินาที (end_sec - start_sec) และเลือกจุดจบหลังประโยคจบ ไม่ตัดคำพูดกลางประโยค
2. บริบทครบ: จุดเริ่มต้นและจุดจบของช่วงเวลาต้องเล่าเรื่องได้เข้าใจ ไม่งง ไม่ตัดจบกลางประโยค
3. ปลอดภัยต่อกฎชุมชน Facebook (Safe for Facebook): ห้ามเลือกช็อตที่มีคำหยาบคายรุนแรง การด่าทอ หมิ่นประมาท หรือเนื้อหาที่เสี่ยงโดนปิดกั้นการมองเห็น
4. ห้ามแต่งคำพูดเอง: opening_quote และ closing_quote ต้องถอดจากคำบรรยายจริงด้านบนเท่านั้น
5. ตอบกลับเป็น JSON Array เท่านั้น ห้ามมีข้อความอื่นนอก JSON

รูปแบบ JSON ที่ต้องส่งกลับ:
[
  {{
    "summary": "สรุปเหตุการณ์สั้น ๆ",
    "start_sec": 120.0,
    "end_sec": 146.0,
    "opening_quote": "ถอดคำพูดประโยคแรกของช็อตนี้จากคำบรรยายจริง",
    "closing_quote": "ถอดคำพูดประโยคสุดท้ายของช็อตนี้จากคำบรรยายจริง",
    "top_title": "พาดหัวตัวโตบนคลิป สั้น กระชับ กระแทกตา ไม่เกิน 38 ตัวอักษร",
    "caption": "สรุปเนื้อหาตามที่ปรากฏในคลิปด้วยภาษาข่าวที่เป็นกลาง ไม่ชี้นำ",
    "hashtags": ["#ที่มาจาก{clean_ch}", "#ข่าว", "#สรุปประเด็น", "#ชื่อรายการ"]
  }}
]"""

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(model)}:generateContent?key={urllib.parse.quote(api_key)}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
    shots = json.loads(raw_text)
    if isinstance(shots, dict):
        shots = [shots]

    # Keep only sentence-complete model ranges already within the locked duration.
    # Do not stretch or truncate timestamps after selection, which could cut speech.
    cleaned = []
    for sh in shots[:num_shots]:
        start = max(0.0, float(sh.get("start_sec", 0.0)))
        end = float(sh.get("end_sec", start + 20.0))
        dur = end - start
        if start < 0 or end > float(duration_sec) or not 15.0 <= dur <= 20.0:
            continue
        sh["start_sec"] = round(start, 1)
        sh["end_sec"] = round(end, 1)
        cleaned.append(sh)
    return cleaned
