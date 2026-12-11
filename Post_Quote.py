import os
import json
import random
import textwrap
import urllib.request
from datetime import datetime, timezone, timedelta
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import requests

API_KEY = os.environ["BUNDLE_API_KEY"]
TEAM_ID = "0b8f8d64-4a18-400e-bc21-fd3d12c64fc2"
FONT_PATH = "CourierPrime-Regular.ttf"
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/courierprime/CourierPrime-Regular.ttf"

QUOTES = [
    ("You don't need a new year. You just need a quiet morning and a real decision.", "unknown", "Save this for the days you feel stuck."),
    ("Stop waiting to feel ready. Consistency builds the confidence you're looking for.", "unknown", "Action comes before clarity."),
    ("Protect your peace. Not everything deserves a reaction or an explanation.", "unknown", "Read that again."),
    ("Small steps every day still beat big plans that never start.", "unknown", "Keep showing up quietly."),
    ("The version of you that you want to meet is on the other side of the habits you keep avoiding.", "unknown", "Start small today."),
    ("You outgrow people and places the moment your peace costs too much.", "unknown", "Reminder for today."),
    ("Discipline is choosing between what you want now and what you want most.", "unknown", "Stay locked in."),
    ("Do it tired. Do it unsure. Just don't let another week pass without trying.", "unknown", "One step at a time."),
    ("Quiet progress is still progress. You don't owe anyone an update.", "unknown", "Keep building in private."),
    ("Overthinking ruins more things than failure ever will.", "unknown", "Let go of what you can't control."),
    ("Your future self is watching what you do with today.", "unknown", "Make today count."),
    ("Rest if you must, but don't quit on the life you promised yourself.", "unknown", "Take a breath, then keep going."),
]

TAGS = "#dailyquote #mindset #typewriterquotes #quietreminders #personalgrowth"

def ensure_font():
    if not os.path.exists(FONT_PATH):
        urllib.request.urlretrieve(FONT_URL, FONT_PATH)

def make_paper_bg(w=1080, h=1920, seed=None):
    rng = np.random.default_rng(seed)
    base = np.full((h, w, 3), [239, 236, 230], dtype=np.float32)
    fine = rng.normal(0, 3.2, size=(h, w, 1)).astype(np.float32)
    low = rng.normal(0, 4.0, size=(h // 8, w // 8, 1)).astype(np.float32)
    low_img = Image.fromarray(np.clip(128 + low[:, :, 0], 0, 255).astype(np.uint8), mode="L")
    low_up = np.array(low_img.resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) - 128.0
    specks = np.zeros((h, w, 1), dtype=np.float32)
    ys = rng.integers(0, h, size=1800)
    xs = rng.integers(0, w, size=1800)
    specks[ys, xs, 0] = rng.uniform(-18, -6, size=1800)
    arr = base + fine + low_up[:, :, None] * 0.65 + specks
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

def render_quote(quote_text, author_text, out_path="quote.jpg"):
    ensure_font()
    w, h = 1080, 1920
    font_quote = ImageFont.truetype(FONT_PATH, 54)
    font_author = ImageFont.truetype(FONT_PATH, 46)
    img = make_paper_bg(w, h)
    draw = ImageDraw.Draw(img)
    wrapped = textwrap.wrap(f"“{quote_text}”", width=26)
    line_h = 74
    total_h = len(wrapped) * line_h + 70
    y = (h - total_h) // 2 - 20
    ink = (30, 29, 27)
    for line in wrapped:
        bb = draw.textbbox((0, 0), line, font=font_quote)
        draw.text(((w - (bb[2] - bb[0])) // 2, y), line, font=font_quote, fill=ink)
        y += line_h
    if author_text:
        y += 14
        auth = f"-{author_text}"
        ab = draw.textbbox((0, 0), auth, font=font_author)
        draw.text(((w - (ab[2] - ab[0])) // 2, y), auth, font=font_author, fill=ink)
    img.save(out_path, quality=95)
    return out_path

def main():
    quote, author, caption = random.choice(QUOTES)
    img_path = render_quote(quote, author)

    headers = {"x-api-key": API_KEY}
    with open(img_path, "rb") as f:
        up = requests.post(
            "https://api.bundle.social/api/v1/upload",
            headers=headers,
            files={"file": ("quote.jpg", f, "image/jpeg")},
            data={"teamId": TEAM_ID},
            timeout=60,
        )
    up.raise_for_status()
    upload_id = up.json()["id"]

    post_date = (datetime.now(timezone.utc) + timedelta(seconds=15)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    payload = {
        "teamId": TEAM_ID,
        "title": "Daily Quote",
        "postDate": post_date,
        "status": "SCHEDULED",
        "socialAccountTypes": ["TIKTOK"],
        "data": {
            "TIKTOK": {
                "type": "IMAGE",
                "text": f"{caption}\n{TAGS}",
                "uploadIds": [upload_id],
                "privacy": "PUBLIC_TO_EVERYONE",
            }
        },
    }
    res = requests.post(
        "https://api.bundle.social/api/v1/post",
        headers={**headers, "Content-Type": "application/json"},
        json=payload,
        timeout=30,
    )
    res.raise_for_status()
    print("Scheduled/Published:", json.dumps(res.json()))

if __name__ == "__main__":
    main()
