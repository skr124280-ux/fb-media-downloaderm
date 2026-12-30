import os
import tempfile
import glob
from flask import Flask, request
import telebot
import yt_dlp

TOKEN = os.environ["BOT_TOKEN"]
SECRET = os.environ["WEBHOOK_SECRET"]
URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@app.route("/")
def home():
    return "FB Media Downloader is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != SECRET:
        return "Unauthorized", 403

    update = telebot.types.Update.de_json(
        request.get_json(force=True)
    )
    bot.process_new_updates([update])
    return "OK", 200

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "Welcome to FB Media Downloader!\n"
        "Send a public Facebook video link."
    )

@bot.message_handler(func=lambda m: bool(m.text))
def download(message):
    url = message.text.strip()

    if not any(x in url.lower() for x in [
        "facebook.com/", "fb.watch/"
    ]):
        bot.reply_to(message, "Send a Facebook video link.")
        return

    status = bot.reply_to(message, "Processing video...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            opts = {
                "format": "best[ext=mp4]/best",
                "outtmpl": folder + "/video.%(ext)s",
                "noplaylist": True,
                "quiet": True,
                "max_filesize": 49 * 1024 * 1024
            }

            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)

            files = glob.glob(folder + "/video.*")
            if not files:
                raise Exception("Video unavailable")

            path = files[0]
            title = info.get("title", "Facebook Video")
            thumb = info.get("thumbnail")

            bot.send_message(
                message.chat.id, "🎬 " + title
            )

            if thumb:
                try:
                    bot.send_photo(message.chat.id, thumb)
                except Exception:
                    pass

            with open(path, "rb") as video:
                bot.send_video(
                    message.chat.id,
                    video,
                    caption=title[:1000]
                )

        bot.delete_message(
            message.chat.id, status.message_id
        )

    except Exception:
        bot.edit_message_text(
            "Sorry! This video is unavailable or unsupported.",
            message.chat.id,
            status.message_id
        )

if __name__ == "__main__":
    bot.set_webhook(
        url=URL + "/webhook",
        secret_token=SECRET
    )

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
