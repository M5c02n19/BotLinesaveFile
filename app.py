from flask import Flask, request
from linebot import LineBotApi, WebhookHandler
from linebot.models import MessageEvent, ImageMessage, FileMessage, TextMessage
import os
from datetime import datetime

# ✅ สร้าง app ก่อนทุกอย่าง
app = Flask(__name__)

# ✅ อ่านจาก Environment Variables (ปลอดภัยกว่า hardcode)
CHANNEL_ACCESS_TOKEN = os.environ.get('CHANNEL_ACCESS_TOKEN', '')
CHANNEL_SECRET = os.environ.get('CHANNEL_SECRET', '')

line_bot_api = LineBotApi(CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)

BASE_PATH = "files"
os.makedirs(BASE_PATH, exist_ok=True)


# 🧹 clean ชื่อ (กัน error path)
def clean_name(name):
    return "".join(c for c in name if c.isalnum() or c in " _-")


# 📌 เขียน log แยก group
def write_group_log(group_folder, text):
    log_path = os.path.join(group_folder, "log.txt")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(text + "\n")


# 👤 ดึงชื่อผู้ใช้
def get_user_name(user_id, group_id=None):
    try:
        if group_id:
            profile = line_bot_api.get_group_member_profile(group_id, user_id)
        else:
            profile = line_bot_api.get_profile(user_id)

        if not profile.display_name:
            return profile.user_id

        return profile.display_name

    except Exception as e:
        print("Get name error:", e)
        return "Unknown"


# 👥 ดึงชื่อกลุ่ม
def get_group_name(group_id):
    try:
        summary = line_bot_api.get_group_summary(group_id)
        return clean_name(summary.group_name)
    except:
        return clean_name(group_id if group_id else "private")


# 🔁 webhook
@app.route("/callback", methods=['POST'])
def callback():
    try:
        signature = request.headers.get('X-Line-Signature', '')
        body = request.get_data(as_text=True)
        handler.handle(body, signature)
    except Exception as e:
        print("ERROR:", e)
    return 'OK'


# 🏠 health check (Render ใช้ตรวจสอบว่า service ทำงานอยู่)
@app.route("/", methods=['GET'])
def health_check():
    return 'LINE Bot is running!', 200


# 📎 รับไฟล์ (รองรับทุกประเภท)
@handler.add(MessageEvent, message=(ImageMessage, FileMessage))
def handle_file(event):
    try:
        message_id = event.message.id
        user_id = event.source.user_id
        group_id = getattr(event.source, 'group_id', None)

        user_name = get_user_name(user_id, group_id)
        group_name = get_group_name(group_id)

        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H-%M-%S")

        # 📂 สร้าง folder
        group_folder = os.path.join(BASE_PATH, group_name)
        os.makedirs(group_folder, exist_ok=True)

        date_folder = os.path.join(group_folder, date_str)
        os.makedirs(date_folder, exist_ok=True)

        content = line_bot_api.get_message_content(message_id)

        # 🔥 ตรวจประเภทไฟล์
        if isinstance(event.message, ImageMessage):
            ext = ".jpg"
        elif isinstance(event.message, FileMessage):
            ext = os.path.splitext(event.message.file_name)[1]
            if ext == "":
                ext = ".dat"
        else:
            ext = ".bin"

        file_path = os.path.join(date_folder, f"{time_str}_{message_id}{ext}")

        # 💾 บันทึกไฟล์
        with open(file_path, 'wb') as f:
            for chunk in content.iter_content():
                f.write(chunk)

        log_msg = f"[FILE] {date_str} {time_str} | {user_name} | {file_path}"
        print(log_msg)
        write_group_log(group_folder, log_msg)

    except Exception as e:
        print("[DOWNLOAD ERROR]", e)


# 💬 รับข้อความ
@handler.add(MessageEvent, message=TextMessage)
def handle_text(event):
    try:
        text = event.message.text
        user_id = event.source.user_id
        group_id = getattr(event.source, 'group_id', None)

        user_name = get_user_name(user_id, group_id)
        group_name = get_group_name(group_id)

        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")

        group_folder = os.path.join(BASE_PATH, group_name)
        os.makedirs(group_folder, exist_ok=True)

        log_msg = f"[TEXT] {date_str} {time_str} | {user_name} | {text}"
        print(log_msg)
        write_group_log(group_folder, log_msg)

    except Exception as e:
        print("[TEXT ERROR]", e)


# ✅ มีแค่อันเดียว อยู่ท้ายสุด
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
