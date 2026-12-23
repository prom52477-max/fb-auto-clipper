#!/usr/bin/env python3
"""
24/7 YouTube-to-Facebook Vertical Clipper Automation Runner
===========================================================
Modes:
  1. Single YouTube URL test:
       python3 run_pipeline.py --url "https://www.youtube.com/watch?v=..."
  2. Run one check across all configured YOUTUBE_CHANNEL_IDS:
       python3 run_pipeline.py --once
  3. Run 24/7 continuous loop:
       python3 run_pipeline.py --daemon
  4. Approve & publish a pending clip from queue/pending/:
       python3 run_pipeline.py --approve <job_id>
  5. Offline self-test (verifies KaiNoei Thai headline + 9:16 letterbox FFmpeg pipeline):
       python3 run_pipeline.py --self-test
"""

import argparse
import json
import os
import sqlite3
import subprocess
import time

from clip_analyzer import (
    analyze_highlights_with_gemini,
    download_video_and_subs,
    fetch_channel_latest_videos,
    render_shots_markdown,
    search_youtube_with_ytdlp,
)
from fb_publisher import save_to_approval_queue, upload_facebook_reel
from scene_analyzer import analyze_video_scenes
from video_composer import compose_vertical_clip

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_DB = os.path.join(BASE_DIR, "state.db")
WORK_DIR = os.path.join(BASE_DIR, "work")
PENDING_DIR = os.path.join(BASE_DIR, "queue", "pending")
PUBLISHED_DIR = os.path.join(BASE_DIR, "queue", "published")


def load_env(env_path: str) -> dict:
    cfg = dict(os.environ)
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(STATE_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_videos (
            video_id TEXT PRIMARY KEY,
            title TEXT,
            status TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


def is_processed(conn: sqlite3.Connection, video_id: str) -> bool:
    cur = conn.execute("SELECT 1 FROM processed_videos WHERE video_id = ?", (video_id,))
    return cur.fetchone() is not None


def mark_processed(conn: sqlite3.Connection, video_id: str, title: str, status: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO processed_videos (video_id, title, status) VALUES (?, ?, ?)",
        (video_id, title, status),
    )
    conn.commit()


def process_single_url(video_url: str, cfg: dict, conn: sqlite3.Connection) -> None:
    print(f"[STEP 1] Downloading video & subtitles: {video_url}")
    video_path, transcript, meta = download_video_and_subs(video_url, WORK_DIR)
    vid = meta["id"]
    title = meta.get("title", vid)
    channel = meta.get("channel", "") or meta.get("uploader", "")
    duration = float(meta.get("duration") or 60.0)

    num_shots = max(1, int(cfg.get("SHOTS_PER_VIDEO", "5")))
    print(f"[STEP 2] AI analyzing up to {num_shots} complete 15–20s news clips for: {title}")
    shots = analyze_highlights_with_gemini(
        video_title=title,
        channel_name=channel,
        duration_sec=duration,
        transcript=transcript,
        api_key=cfg.get("GEMINI_API_KEY", ""),
        model=cfg.get("GEMINI_MODEL", "gemini-2.5-flash"),
        num_shots=num_shots,
    )

    # Save the exact structured Markdown report requested by the user
    os.makedirs(PENDING_DIR, exist_ok=True)
    report_md_path = os.path.join(PENDING_DIR, f"{vid}_report.md")
    with open(report_md_path, "w", encoding="utf-8") as f_md:
        f_md.write(render_shots_markdown(shots, video_url, title, channel))
    print(f"[OK] Saved 5-shot editorial report: {report_md_path}")

    # This workflow always writes review material to queue/pending/ only.
    auto_pub = False
    for idx, sh in enumerate(shots, start=1):
        job_id = f"{vid}_shot{idx}"
        out_mp4 = os.path.join(PENDING_DIR, f"{job_id}_reel.mp4")
        preview_png = os.path.join(PENDING_DIR, f"{job_id}_preview.png")
        print(
            f"[STEP 3.{idx}] Composing 9:16 letterbox video ({sh['start_sec']}s -> {sh['end_sec']}s) "
            f"with lower headline: {sh['top_title']}"
        )
        # Auto-detect camera cuts & active speaker framing per scene before composing
        seg_tmp = os.path.join(WORK_DIR, f"{job_id}_raw.mp4")
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{sh['start_sec']:.2f}",
                "-t", f"{max(3.0, sh['end_sec'] - sh['start_sec']):.2f}",
                "-i", video_path, "-c", "copy", seg_tmp,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        auto_cuts = analyze_video_scenes(seg_tmp) if os.path.exists(seg_tmp) else None

        compose_vertical_clip(
            input_video=video_path,
            output_video=out_mp4,
            start_sec=sh["start_sec"],
            end_sec=sh["end_sec"],
            headline=sh["top_title"],
            bg_style=cfg.get("BG_STYLE", "blur"),
            speaker_cuts=auto_cuts,
            credit_text=f"CR : {channel or 'YouTube'}",
        )

        # Keep a representative PNG next to every pending video for required visual review.
        subprocess.run(
            ["ffmpeg", "-y", "-ss", "1.0", "-i", out_mp4, "-frames:v", "1", preview_png],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        hashtags_str = " ".join(sh.get("hashtags", []))
        full_description = f"{sh['caption']}\n\n{hashtags_str}".strip()
        meta_record = {
            "job_id": job_id,
            "shot_index": idx,
            "summary": sh.get("summary", ""),
            "source_url": video_url,
            "source_title": title,
            "source_channel": channel,
            "opening_quote": sh.get("opening_quote", ""),
            "closing_quote": sh.get("closing_quote", ""),
            "top_title": sh["top_title"],
            "description": full_description,
            "caption": sh.get("caption", ""),
            "hashtags": sh.get("hashtags", []),
            "preview_path": preview_png,
            "start_sec": sh["start_sec"],
            "end_sec": sh["end_sec"],
        }

        if auto_pub:
            print(f"[STEP 4.{idx}] AUTO_PUBLISH=true -> Uploading Reel to Facebook Page...")
            res = upload_facebook_reel(
                video_path=out_mp4,
                description=full_description,
                page_id=cfg.get("FB_PAGE_ID", ""),
                access_token=cfg.get("FB_PAGE_ACCESS_TOKEN", ""),
                graph_version=cfg.get("FB_GRAPH_VERSION", "v27.0"),
            )
            os.makedirs(PUBLISHED_DIR, exist_ok=True)
            with open(os.path.join(PUBLISHED_DIR, f"{job_id}.json"), "w", encoding="utf-8") as f:
                json.dump({**meta_record, "fb_response": res}, f, ensure_ascii=False, indent=2)
            print(f"[OK] Published shot {idx} to Facebook! video_id={res['video_id']}")
        else:
            meta_path = save_to_approval_queue(PENDING_DIR, job_id, out_mp4, meta_record)
            print(f"[OK] Shot {idx} saved to Approval Queue: {meta_path}")
            print(f"     To publish: python3 run_pipeline.py --approve {job_id}")

    mark_processed(conn, vid, title, "published" if auto_pub else "pending_approval")


def approve_job(job_id: str, cfg: dict, conn: sqlite3.Connection) -> None:
    meta_path = os.path.join(PENDING_DIR, f"{job_id}.json")
    if not os.path.exists(meta_path):
        raise FileNotFoundError(f"Pending job not found: {meta_path}")
    with open(meta_path, "r", encoding="utf-8") as f:
        job = json.load(f)

    res = upload_facebook_reel(
        video_path=job["video_path"],
        description=job["description"],
        page_id=cfg.get("FB_PAGE_ID", ""),
        access_token=cfg.get("FB_PAGE_ACCESS_TOKEN", ""),
        graph_version=cfg.get("FB_GRAPH_VERSION", "v21.0"),
    )
    os.makedirs(PUBLISHED_DIR, exist_ok=True)
    with open(os.path.join(PUBLISHED_DIR, f"{job_id}.json"), "w", encoding="utf-8") as f:
        json.dump({**job, "status": "published", "fb_response": res}, f, ensure_ascii=False, indent=2)
    mark_processed(conn, job_id, job.get("source_title", job_id), "published")
    print(f"[OK] Approved & Published to Facebook! video_id={res['video_id']}")


def count_posts_last_24h(conn: sqlite3.Connection) -> int:
    cur = conn.execute(
        "SELECT COUNT(*) FROM processed_videos WHERE status = 'published' "
        "AND created_at >= datetime('now', '-1 day')"
    )
    return int(cur.fetchone()[0])


def cleanup_work_video(video_id: str) -> None:
    """Remove bulky temporary source downloads from work/ after clipping to keep server disk clean."""
    if not os.path.isdir(WORK_DIR):
        return
    for fname in os.listdir(WORK_DIR):
        if fname.startswith(video_id + "."):
            try:
                os.remove(os.path.join(WORK_DIR, fname))
            except OSError:
                pass


def run_channel_scan(cfg: dict, conn: sqlite3.Connection) -> None:
    max_per_day = max(1, int(cfg.get("MAX_POSTS_PER_DAY", "6")))
    channels = [c.strip() for c in cfg.get("YOUTUBE_CHANNEL_IDS", "").split(",") if c.strip()]
    queries = [q.strip() for q in cfg.get("YOUTUBE_SEARCH_QUERIES", "").split(",") if q.strip()]

    if not channels and not queries:
        print("[WARN] Set YOUTUBE_CHANNEL_IDS or YOUTUBE_SEARCH_QUERIES in .env, or test with --url.")
        return

    candidates = []
    for ch_id in channels:
        print(f"[SCAN] Checking YouTube channel RSS: {ch_id}")
        try:
            candidates.extend(fetch_channel_latest_videos(ch_id, limit=3))
        except Exception as e:
            print(f"[ERROR] Failed fetching RSS for {ch_id}: {e}")

    for q in queries:
        print(f"[SEARCH] Searching YouTube via yt-dlp: {q}")
        try:
            candidates.extend(search_youtube_with_ytdlp(q, limit=4))
        except Exception as e:
            print(f"[ERROR] Failed yt-dlp search for '{q}': {e}")

    seen_ids = set()
    for v in candidates:
        vid = v["video_id"]
        if vid in seen_ids or is_processed(conn, vid):
            continue
        seen_ids.add(vid)

        if count_posts_last_24h(conn) >= max_per_day:
            print(f"[LIMIT] Reached daily limit ({max_per_day} videos/24h). Waiting for next window.")
            break

        try:
            process_single_url(v["url"], cfg, conn)
        except Exception as e:
            print(f"[ERROR] Failed processing {v['url']}: {e}")
        finally:
            cleanup_work_video(vid)


def run_self_test() -> None:
    """Create a synthetic 16:9 test clip and verify 9:16 letterbox + Thai top headline pipeline."""
    os.makedirs(WORK_DIR, exist_ok=True)
    test_in = os.path.join(WORK_DIR, "selftest_16x9.mp4")
    test_out = os.path.join(PENDING_DIR, "selftest_9x16_reel.mp4")
    test_frame = os.path.join(PENDING_DIR, "selftest_preview_frame.png")

    # Generate an 18s source so the composer can exercise the locked 15–20s range.
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=18",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=18",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            test_in,
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    compose_vertical_clip(
        input_video=test_in,
        output_video=test_out,
        start_sec=0.0,
        end_sec=16.0,
        headline="ช็อตเดือดวันนี้! พีคจนตั้งตัวไม่ทัน",
        bg_style="blur",
    )

    # Extract 1 preview frame for visual QA
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "1.0", "-i", test_out, "-vframes", "1", test_frame],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    print(f"[OK] Self-test video rendered: {test_out}")
    print(f"[OK] Self-test preview frame:  {test_frame}")


def main() -> None:
    parser = argparse.ArgumentParser(description="24/7 YouTube-to-Facebook Vertical Clipper")
    parser.add_argument("--url", help="Process a single YouTube video URL")
    parser.add_argument("--once", action="store_true", help="Scan configured YouTube channels once")
    parser.add_argument("--daemon", action="store_true", help="Run continuously 24/7")
    parser.add_argument("--approve", help="Approve and publish a pending job_id to Facebook")
    parser.add_argument("--self-test", action="store_true", help="Run offline FFmpeg + Thai font self-test")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    cfg = load_env(os.path.join(BASE_DIR, ".env"))
    conn = init_db()

    if args.url:
        process_single_url(args.url, cfg, conn)
    elif args.approve:
        approve_job(args.approve, cfg, conn)
    elif args.once:
        run_channel_scan(cfg, conn)
    elif args.daemon:
        interval = max(5, int(cfg.get("POLL_INTERVAL_MINUTES", "60")))
        print(f"[DAEMON] Running 24/7 scanner every {interval} minutes (Ctrl+C to stop)...")
        while True:
            run_channel_scan(cfg, conn)
            time.sleep(interval * 60)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
