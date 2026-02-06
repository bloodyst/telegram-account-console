# Telegram Account Console

Desktop GUI application for managing Telegram business accounts and handling incoming private messages with configurable auto-reply logic.

The project is designed as a **business inbox assistant** for support, sales, and customer communication — **not** for mass messaging or spam.

---

## ✨ Features

- GUI application (desktop)
- Manage multiple Telegram accounts from a single interface
- QR-code authorization (recommended)
- Automatic reply to incoming private messages
- Two-step reply logic with configurable delays
- Automatic stop after follow-up message
- Per-chat state tracking (no duplicate replies)
- Start/stop individual accounts or all at once
- Real-time logs inside the interface
- Safe session handling (no credentials stored in code)

---

## 🧠 How It Works

For each incoming private message:

1. The assistant waits for a configured delay
2. Sends the first reply
3. Waits for a second configured delay
4. Sends a follow-up message
5. Stops responding to this chat permanently

Each chat is processed **only once** — repeated messages do not trigger duplicate replies.

---
## 🚀 Quick Start

### 1. Install Python
Python **3.10+** is recommended.

### 2. Install dependencies
```bash
pip install telethon qrcode[pil] pillow
```

### 3. Run the application
```bash
python bot_manager.py
```

---

## 🔑 Telegram API Credentials

To add a Telegram account, you need an API ID and API Hash.

1. Go to https://my.telegram.org
2. Log in with your phone number
3. Open API development tools
4. Create an application
5. Copy api_id and api_hash

---

## ➕ Adding an Account

1. Launch the application
2. Click Add account
3. Enter:
   - Phone number
   - API ID
   - API Hash
4. Choose an authorization method:
   - QR-code login (recommended)
   - SMS code
   - Existing session (automatic if session file exists)

The application will automatically create and manage session files locally.

---

⚙️ Configuration

All runtime settings are managed automatically via the GUI and stored in:

```arduino
config/settings.json
```

This file is generated and updated by the application itself and does not need to be edited manually.

---

## 🖥 Interface Overview

Main actions:
1. [x] Add account
2. [x] 
3. [x] QR authorization
4. [x] 
5. [x] Start all accounts
6. [x] 
7. [x] Stop all accounts
8. [x] 
9. [x] Configure delays

Account context menu:
1. [x] Start / Stop account
2. [ ] 
3. [x] Edit reply messages
4. [ ] 
5. [x] Remove account

---

## 🛡 Safety & Usage Notes

* This project is intended for business communication and support

* It does not implement mass messaging or broadcast functionality

* Session files are never shared or uploaded
* Respect Telegram Terms of Service
* Avoid unsolicited messaging

---

## 📦 Packaging (Optional)

To build a standalone executable:

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole \
  --add-data="sessions;." \
  --add-data="config;." \
  bot_manager.py
```

---

## 📌 Status

This project is a production-ready proof-of-concept and can be extended with:

* Persistent chat state storage

* Rate limiting

* Whitelists / blacklists

* Manual approval modes

---

## 📄 License

This project is provided for educational and business use.