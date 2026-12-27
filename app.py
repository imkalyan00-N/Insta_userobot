import os
import time
import random
import threading
from collections import deque
from urllib.parse import unquote
from flask import Flask, jsonify
from instagrapi import Client

app = Flask(__name__)

SESSION_ID = unquote("27258497231%3AGxZG1yQk3bU9mO%3A23%3AAYm9FsFg1DAfK4-ViJljRWO6OI9IDtJmcIfdrMNMMQ".strip())

WHITELIST_USERNAMES = {
    u.strip().lower().lstrip("@")
    for u in os.environ.get("WHITELIST_USERNAMES", "").split(",")
    if u.strip()
}

MAX_WARNINGS = 3

WELCOME_MSG = (
    "✦ 𝗣𝗠 𝗦𝗘𝗖𝗨𝗥𝗜𝗧𝗬 𝗔𝗖𝗧𝗜𝗩𝗘 ✦\n"
    "━━━━━━━━━━━━━━━\n"
    "ʜᴇʏ! ᴍᴀ ᴏᴡɴᴇʀ ɪᴘᴘᴜᴅᴜ ʙᴜsʏ ɢᴀ ᴜɴɴᴀʀᴜ.\n\n"
    "▸ ᴏᴡɴᴇʀ ᴠᴀᴄʜᴇᴅᴀᴋᴀ ᴡᴀɪᴛ ᴄʜᴇʏʏᴀɴᴅɪ.\n"
    "▸ ʀᴇᴘʟʏ ʀᴀᴋᴜɴᴅᴀ ᴍᴀʟʟɪ ᴍsɢ ᴄʜᴇʏʏᴏᴅᴅᴜ.\n\n"
    "⚠ ᴇxᴛʀᴀ ᴍsɢs ᴘᴇᴅɪᴛʜᴇ ᴡᴀʀɴɪɴɢs ᴠᴀᴄʜɪ ᴀᴜᴛᴏ-ʙʟᴏᴄᴋ ᴀᴠᴜᴛʜᴀʀᴜ.\n"
    "━━━━━━━━━━━━━━━"
)

BLOCK_MSG = (
    "🚫 𝗔𝗖𝗖𝗘𝗦𝗦 𝗗𝗘𝗡𝗜𝗘𝗗 • 𝗕𝗟𝗢𝗖𝗞𝗘𝗗 🚫\n"
    "━━━━━━━━━━━━━━━\n"
    "ᴡᴀʀɴɪɴɢs ɪᴄʜɪɴᴀ ᴠɪɴᴀʟᴇᴅᴜ ᴋᴀʙᴀᴛᴛɪ ɴɪɴɴᴜ ʙʟᴏᴄᴋ ᴄʜᴇʏᴀᴅᴀᴍ ᴊᴀʀɪɢɪɴᴅɪ.\n"
    "━━━━━━━━━━━━━━━"
)

APPROVED_MSG = (
    "✦ 𝗔𝗣𝗣𝗥𝗢𝗩𝗘𝗗 ✦\n"
    "━━━━━━━━━━━━━━━\n"
    "ɴɪɴɴᴜ ᴍᴀ ᴏᴡɴᴇʀ ᴀᴘᴘʀᴏᴠᴇ ᴄʜᴇsᴀʀᴜ. ɪᴋᴀ ꜰʀᴇᴇ ɢᴀ ᴍsɢ ᴄʜᴇʏʏᴏᴄʜᴜ.\n"
    "━━━━━━━━━━━━━━━"
)

DISAPPROVED_MSG = (
    "✦ 𝗗𝗜𝗦𝗔𝗣𝗣𝗥𝗢𝗩𝗘𝗗 ✦\n"
    "━━━━━━━━━━━━━━━\n"
    "ɴᴇᴇ ᴀᴘᴘʀᴏᴠᴀʟ ʀᴇᴍᴏᴠᴇ ᴄʜᴇʏᴀʙᴀᴅɪɴᴅɪ.\n"
    "━━━━━━━━━━━━━━━"
)

approved_ids = set()
user_strikes = {}
processed_msgs = deque(maxlen=500)
bot_status = {"logged_in": False, "username": "", "error": ""}


def format_warning(warn_count):
    remaining = MAX_WARNINGS - warn_count
    return (
        f"⚠ 𝗪𝗔𝗥𝗡𝗜𝗡𝗚 [{warn_count}/{MAX_WARNINGS}] ⚠\n"
        "━━━━━━━━━━━━━━━\n"
        "ᴍᴀ ᴏᴡɴᴇʀ ᴠᴀᴄʜᴇᴅᴀᴋᴀ ᴡᴀɪᴛ ᴄʜᴇʏʏᴀɴᴅɪ ᴀɴɪ ᴄʜᴇᴘᴘᴀɴᴜ ᴋᴀᴅᴀ!\n\n"
        "▸ ᴍᴀʟʟɪ ᴍsɢ ᴄʜᴇsᴛʜᴇ sʏsᴛᴇᴍ ᴀᴜᴛᴏᴍᴀᴛɪᴄ ɢᴀ ʙʟᴏᴄᴋ ᴄʜᴇsᴛᴜɴᴅɪ.\n"
        f"▸ ʀᴇᴍᴀɪɴɪɴɢ ᴄʜᴀɴᴄᴇs: {remaining}\n"
        "━━━━━━━━━━━━━━━"
    )


def send_reply(cl, thread_id, text):
    sent = cl.direct_send(text, thread_ids=[thread_id])
    if sent and getattr(sent, "id", None):
        processed_msgs.append(sent.id)


def start_userbot():
    if not SESSION_ID:
        bot_status["error"] = "SESSION_ID missing"
        return

    cl = Client()

    try:
        cl.login_by_sessionid(SESSION_ID)
        my_id = str(cl.user_id)
        bot_status["logged_in"] = True
        bot_status["username"] = cl.username or my_id
        bot_status["error"] = ""
    except Exception as e:
        bot_status["error"] = str(e)
        return

    try:
        initial_threads = cl.direct_threads(amount=15)
        for thread in initial_threads:
            if thread.messages:
                processed_msgs.append(thread.messages[0].id)
    except Exception:
        pass

    while True:
        try:
            threads = cl.direct_threads(amount=8)
            for thread in threads:
                if len(thread.users) != 1 or not thread.messages:
                    continue

                last_msg = thread.messages[0]
                if last_msg.id in processed_msgs:
                    continue

                processed_msgs.append(last_msg.id)
                other_user = thread.users[0]
                other_id = str(other_user.pk)
                other_username = (other_user.username or "").lower()
                sender_id = str(last_msg.user_id)
                text = (last_msg.text or "").strip().lower()

                if sender_id == my_id:
                    if text in (".a", ".approve"):
                        approved_ids.add(other_id)
                        user_strikes.pop(other_id, None)
                        send_reply(cl, thread.id, APPROVED_MSG)
                    elif text in (".d", ".disapprove"):
                        approved_ids.discard(other_id)
                        user_strikes.pop(other_id, None)
                        send_reply(cl, thread.id, DISAPPROVED_MSG)
                    elif text in (".b", ".block"):
                        send_reply(cl, thread.id, BLOCK_MSG)
                        time.sleep(0.8)
                        cl.user_block(other_user.pk)
                        user_strikes.pop(other_id, None)
                    continue

                if other_id in approved_ids or other_username in WHITELIST_USERNAMES:
                    continue

                strikes = user_strikes.get(other_id, 0) + 1
                user_strikes[other_id] = strikes

                if strikes == 1:
                    send_reply(cl, thread.id, WELCOME_MSG)
                elif strikes <= MAX_WARNINGS + 1:
                    warn_count = strikes - 1
                    send_reply(cl, thread.id, format_warning(warn_count))
                else:
                    send_reply(cl, thread.id, BLOCK_MSG)
                    time.sleep(0.8)
                    cl.user_block(other_user.pk)
                    user_strikes.pop(other_id, None)

            bot_status["error"] = ""
            time.sleep(random.uniform(2.5, 4.0))

        except Exception as e:
            bot_status["error"] = str(e)
            time.sleep(30)


@app.route("/")
def health():
    return jsonify({
        "service": "IG PM Permit Userbot",
        "logged_in": bot_status["logged_in"],
        "account": bot_status["username"],
        "approved_count": len(approved_ids),
        "error": bot_status["error"]
    })


threading.Thread(target=start_userbot, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
