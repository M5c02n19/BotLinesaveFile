import os
from datetime import datetime

from googleapiclient.discovery import build
from google.oauth2 import service_account
from googleapiclient.http import MediaFileUpload

# 🔐 config
SCOPES = ['https://www.googleapis.com/auth/drive']
SERVICE_ACCOUNT_FILE = 'credentials.json'   # ไฟล์ที่โหลดจาก Google Cloud

# 📂 root folder (สร้างใน Drive แล้ว share ให้ service account)
ROOT_FOLDER_ID = 'PUT_YOUR_FOLDER_ID_HERE'


# 🔧 สร้าง service
def get_drive_service():
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=SCOPES
    )
    return build('drive', 'v3', credentials=creds)


# 📁 หา folder (ถ้ามีแล้ว)
def find_folder(service, name, parent_id):
    query = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and '{parent_id}' in parents and trashed=false"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get('files', [])

    if files:
        return files[0]['id']
    return None


# 📁 สร้าง folder
def create_folder(service, name, parent_id):
    file_metadata = {
        'name': name,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [parent_id]
    }
    folder = service.files().create(body=file_metadata, fields='id').execute()
    return folder.get('id')


# 📂 หา หรือ สร้าง folder
def get_or_create_folder(service, name, parent_id):
    folder_id = find_folder(service, name, parent_id)
    if folder_id:
        return folder_id
    return create_folder(service, name, parent_id)


# ☁️ upload file (หลัก)
def upload_file_to_drive(file_path, group_name):
    service = get_drive_service()

    # 📅 วันที่
    date_str = datetime.now().strftime("%Y-%m-%d")

    # 📂 สร้าง folder group
    group_folder_id = get_or_create_folder(service, group_name, ROOT_FOLDER_ID)

    # 📂 สร้าง folder date
    date_folder_id = get_or_create_folder(service, date_str, group_folder_id)

    # 📄 file name
    file_name = os.path.basename(file_path)

    # 📤 upload
    file_metadata = {
        'name': file_name,
        'parents': [date_folder_id]
    }

    media = MediaFileUpload(file_path, resumable=True)

    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()

    print("✅ Upload success:", file.get('id'))


# 🧪 ทดสอบ
if __name__ == "__main__":
    # 🔥 ใส่ path ไฟล์ที่ต้องการ upload
    test_file = "test.jpg"

    # 🔥 ใส่ชื่อ group
    group_name = "TestGroup"

    upload_file_to_drive(test_file, group_name)
