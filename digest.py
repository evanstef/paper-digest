"""Kirim paper AI terpopuler kemarin (Hugging Face Daily Papers) + artikel blog lab AI ke WhatsApp."""

import gzip
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

WA_URL = os.environ.get("WA_URL", "http://wa-bot:3900")
WA_API_KEY = os.environ.get("WA_API_KEY", "")
WA_TUJUAN = os.environ.get("WA_TUJUAN", "")
JUMLAH_PAPER = int(os.environ.get("JUMLAH_PAPER", "5"))
DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
DRY_RUN = os.environ.get("DRY_RUN") == "1"

BLOG = {
    "OpenAI": "https://openai.com/news/rss.xml",
    "DeepMind": "https://deepmind.google/blog/rss.xml",
    "Google Research": "https://research.google/blog/rss/",
}
LINK_DIABAIKAN = ("/business/customer-stories/",)  # testimoni klien, bukan riset
UMUR_BLOG_MAKS = timedelta(days=3)
BATAS_CATATAN = 1000

WIB = timezone(timedelta(hours=7))
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def ambil(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (paper-digest)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        isi = r.read()
    # feed DeepMind kadang dikirim gzip tanpa header Content-Encoding
    return gzip.decompress(isi) if isi[:2] == b"\x1f\x8b" else isi


def paper_kemarin() -> list[dict]:
    # dijalankan pagi WIB; "kemarin" versi UTC = hari yang upvote-nya sudah matang
    tanggal = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    data = json.loads(ambil(f"https://huggingface.co/api/daily_papers?date={tanggal}&limit=100"))
    hasil = [
        {"id": p["paper"]["id"], "judul": " ".join(p["paper"]["title"].split()), "upvote": p["paper"].get("upvotes", 0)}
        for p in data
    ]
    return sorted(hasil, key=lambda p: p["upvote"], reverse=True)


def artikel_blog() -> list[dict]:
    batas = datetime.now(timezone.utc) - UMUR_BLOG_MAKS
    hasil = []
    for sumber, url in BLOG.items():
        try:
            akar = ET.fromstring(ambil(url))
        except Exception as e:  # satu feed rusak jangan gagalkan semuanya
            print(f"[peringatan] feed {sumber} gagal: {e}", file=sys.stderr)
            continue
        for item in akar.iter("item"):
            link, judul, tgl = item.findtext("link"), item.findtext("title"), item.findtext("pubDate")
            if not (link and judul and tgl) or any(x in link for x in LINK_DIABAIKAN):
                continue
            try:
                terbit = parsedate_to_datetime(tgl)
            except (TypeError, ValueError):
                continue
            if terbit >= batas:
                hasil.append({"sumber": sumber, "judul": " ".join(judul.split()), "link": link.strip()})
    return hasil


def susun_pesan(paper: list[dict], blog: list[dict]) -> str:
    kini = datetime.now(WIB)
    baris = [f"📄 *Paper AI Hari Ini — {kini.day} {BULAN[kini.month - 1]} {kini.year}*", ""]
    if paper:
        for i, p in enumerate(paper, 1):
            baris += [f"{i}. {p['judul']} (👍 {p['upvote']})", f"   https://arxiv.org/abs/{p['id']}"]
    else:
        baris.append("Tidak ada paper baru (akhir pekan / belum ada rilis).")
    if blog:
        baris += ["", "📰 *Blog*"]
        for b in blog:
            baris += [f"• {b['sumber']} — {b['judul']}", f"   {b['link']}"]
    return "\n".join(baris)


def kirim_wa(teks: str) -> None:
    body = json.dumps({"chatId": WA_TUJUAN, "message": teks}).encode()
    headers = {"Content-Type": "application/json"}
    if WA_API_KEY:
        headers["X-API-KEY"] = WA_API_KEY
    req = urllib.request.Request(f"{WA_URL}/send", data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def main() -> None:
    berkas = DATA_DIR / "sent.json"
    terkirim = json.loads(berkas.read_text()) if berkas.exists() else {"paper": [], "blog": []}

    paper = [p for p in paper_kemarin() if p["id"] not in terkirim["paper"]][:JUMLAH_PAPER]
    blog = [b for b in artikel_blog() if b["link"] not in terkirim["blog"]]
    teks = susun_pesan(paper, blog)

    if DRY_RUN:
        print(teks)
        return
    if not WA_TUJUAN:
        sys.exit("WA_TUJUAN belum diatur")

    kirim_wa(teks)
    terkirim["paper"] = (terkirim["paper"] + [p["id"] for p in paper])[-BATAS_CATATAN:]
    terkirim["blog"] = (terkirim["blog"] + [b["link"] for b in blog])[-BATAS_CATATAN:]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    berkas.write_text(json.dumps(terkirim))
    print(f"terkirim: {len(paper)} paper, {len(blog)} blog")


if __name__ == "__main__":
    main()
