"""
Official Meta Facebook Graph API Reels Publisher (with Approval Queue Guardrail)
================================================================================
Implements Meta's official 3-step Facebook Page Reels upload flow:
  Step 1: POST /{page-id}/video_reels (upload_phase=start) -> video_id, upload_url
  Step 2: POST {upload_url} (binary MP4 upload with offset=0, file_size)
  Step 3: POST /{page-id}/video_reels (upload_phase=finish, video_state=PUBLISHED|DRAFT)

Default AUTO_PUBLISH=false saves clips + metadata into queue/pending/ for human review.
"""

import json
import os
import urllib.parse
import urllib.request


def upload_facebook_reel(
    video_path: str,
    description: str,
    page_id: str,
    access_token: str,
    graph_version: str = "v27.0",
    publish_state: str = "PUBLISHED",
) -> dict:
    """Upload a vertical MP4 to a Facebook Page as a Reel via official Meta Graph API."""
    if not page_id or not access_token:
        raise ValueError("FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN are required in .env to upload to Facebook.")

    file_size = os.path.getsize(video_path)
    base_url = f"https://graph.facebook.com/{graph_version}/{page_id}/video_reels"

    # Step 1: Initialize upload session
    init_params = urllib.parse.urlencode(
        {"upload_phase": "start", "access_token": access_token}
    ).encode("utf-8")
    req1 = urllib.request.Request(base_url, data=init_params, method="POST")
    with urllib.request.urlopen(req1, timeout=30) as resp1:
        init_res = json.loads(resp1.read().decode("utf-8"))

    video_id = init_res["video_id"]
    upload_url = init_res.get("upload_url", f"https://rupload.facebook.com/video-upload/{graph_version}/{video_id}")

    # Step 2: Upload binary MP4 file
    with open(video_path, "rb") as f_vid:
        video_bytes = f_vid.read()
    req2 = urllib.request.Request(
        upload_url,
        data=video_bytes,
        headers={
            "Authorization": f"OAuth {access_token}",
            "offset": "0",
            "file_size": str(file_size),
            "Content-Type": "application/octet-stream",
        },
        method="POST",
    )
    with urllib.request.urlopen(req2, timeout=180) as resp2:
        upload_res = json.loads(resp2.read().decode("utf-8"))

    # Step 3: Finish & publish (or save as DRAFT)
    finish_params = urllib.parse.urlencode(
        {
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": publish_state,
            "description": description,
            "access_token": access_token,
        }
    ).encode("utf-8")
    req3 = urllib.request.Request(base_url, data=finish_params, method="POST")
    with urllib.request.urlopen(req3, timeout=60) as resp3:
        finish_res = json.loads(resp3.read().decode("utf-8"))

    return {"video_id": video_id, "upload": upload_res, "finish": finish_res}


def save_to_approval_queue(queue_dir: str, job_id: str, video_path: str, metadata: dict) -> str:
    """Save rendered clip metadata into queue/pending/ for human review before posting."""
    os.makedirs(queue_dir, exist_ok=True)
    meta_path = os.path.join(queue_dir, f"{job_id}.json")
    payload = {**metadata, "video_path": video_path, "status": "pending_approval"}
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return meta_path
