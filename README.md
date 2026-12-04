# paper-digest

Tiap pagi kirim 5 paper AI terpopuler kemarin (Hugging Face Daily Papers) + artikel baru
blog OpenAI / DeepMind / Google Research ke WhatsApp lewat `wa-bot` (personal-bot-whatsapp).
Tanpa dependensi — cuma Python standar.

## Coba lokal (tanpa kirim)
```
DRY_RUN=1 DATA_DIR=./data python3 digest.py
```

## Pasang di VPS
```
git clone https://github.com/evanstef/paper-digest.git ~/paper-digest
cd ~/paper-digest && cp .env.example .env && chmod 600 .env   # isi WA_API_KEY & WA_TUJUAN
mkdir -p data && docker build -t paper-digest .
```
Crontab (sudah `CRON_TZ=Asia/Jakarta`) — 08.50 WIB, setelah refresh sesi WA 08.40:
```
50 8 * * * docker run --rm --network <network-wa-bot> --env-file ~/paper-digest/.env -v ~/paper-digest/data:/data paper-digest >> ~/paper-digest/cron.log 2>&1
```
