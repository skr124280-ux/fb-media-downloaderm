import os
import tempfile
import telebot
import yt_dlp

TOKEN = os.environ["BOT_TOKEN"]
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "Welcome to FB Media Downloader!\n\n"
        "Send a public Facebook video link."
    )

@bot.message_handler(func=lambda m: bool(m.text))
def download(message):
    url = message.text.strip()

    if not ("facebook.com/" in url.lower()
            or "fb.watch/" in url.lower()):
        bot.reply_to(message, "Please send a Facebook video link.")
        return

    status = bot.reply_to(message, "Processing your video...")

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
                path = ydl.prepare_filename(info)

            title = info.get("title", "Facebook Video")
            thumbnail = info.get("thumbnail")

            bot.send_message(
                message.chat.id,
                "🎬 " + title
            )

            if thumbnail:
                try:
                    bot.send_photo(message.chat.id, thumbnail)
                except Exception:
                    pass

            if not os.path.exists(path):
                raise Exception("Video unavailable")

            with open(path, "rb") as video:
                bot.send_video(
                    message.chat.id,
                    video,
                    caption=title
                )

        bot.delete_message(
            message.chat.id,
            status.message_id
        )

    except Exception:
        bot.edit_message_text(
            "Video unavailable or unsupported.",
            message.chat.id,
            status.message_id
        )

bot.infinity_polling(skip_pending=True)
