# 🚀 Free Fire Like API

<p align="center">
  <img src="./logo.png" width="140" alt="SIAM CODEX Logo">
</p>

<h1 align="center">FREE FIRE LIKE API</h1>

<p align="center">
  ⚡ Ultra Fast Async Like API Using Flask + AES + Protobuf
</p>

<p align="center">
  <a href="https://t.me/SIAM_CODEXX">
    <img src="https://img.shields.io/badge/Telegram-SIAM_CODEXX-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white">
  </a>

  <a href="https://t.me/SIAM_CODEX_FILES">
    <img src="https://img.shields.io/badge/Channel-SIAM CODEX OFC-black?style=for-the-badge&logo=google-chrome&logoColor=white">
  </a>
</p>

---

# ✨ Features

- ⚡ Ultra Fast Async Request System
- 🔐 AES CBC Encryption
- 📦 Protobuf Serialization
- 🌍 Multi Region Support
- 🧠 Smart Token Loader
- 🚀 Flask REST API
- 📊 Real Like Count Response
- 🔥 OB55 Supported
- 🛡 Full Error Handling
- ⚙️ VPS Optimized

---

# 🌍 Supported Regions

| Region | Code |
|--------|------|
| Bangladesh | BD |
| India | IND |
| Brazil | BR |
| United States | US |
| North America | NA |
| SAC | SAC |

---

# 📂 Project Structure

```bash
project/
│
├── app.py
│
├── like_pb2.py
├── like_count_pb2.py
├── uid_generator_pb2.py
│
├── token_bd.json
├── token_br.json
├── token_ind.json
│
├── requirements.txt
│
└── README.md
```

---

# 📦 Requirements

## Install Packages

```bash
pip install -r requirements.txt
```

## requirements.txt

```txt
flask
aiohttp
requests
pycryptodome
protobuf
```

---

# 📁 Token Files

## token_bd.json

```json
[
  {
    "token": "YOUR_JWT_TOKEN"
  },
  {
    "token": "YOUR_JWT_TOKEN_2"
  }
]
```

## token_br.json

```json
[
  {
    "token": "YOUR_JWT_TOKEN"
  }
]
```

## token_ind.json

```json
[
  {
    "token": "YOUR_JWT_TOKEN"
  }
]
```

---

# ▶️ Run Server

```bash
python app.py
```

Server Running On:

```bash
http://127.0.0.1:5000
```

---

# ⚙️ Production Deployment

# Gunicorn

```bash
gunicorn -w 4 -k gthread -b 0.0.0.0:5000 app:app
```

# PM2

```bash
pm2 start app.py --interpreter python3 --name ff-like-api
```

# Supervisor

```bash
sudo nano /etc/supervisor/conf.d/fflike.conf
```

## Config

```ini
[program:fflike]
directory=/root/project
command=python3 app.py
autostart=true
autorestart=true
stderr_logfile=/var/log/fflike.err.log
stdout_logfile=/var/log/fflike.out.log
```

## Restart Supervisor

```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl restart fflike
```

---

# 📌 API Endpoint

```bash
GET /like?uid={uid}&server_name={region}
```

---

# ✅ Example Request

```bash
https://your-domain.com/like?uid=123456789&server_name=BD
```

---

# ✅ Example Response

```json
{
  "LikesGivenByAPI": 220,
  "LikesafterCommand": 9,978,512,
  "LikesbeforeCommand": 9978292,
  "PlayerNickname": "SIAM CODEX",
  "UID": 10000001,
  "status": 1
}
```

---

# 📊 Response Explanation

| Key | Description |
|-----|-------------|
| LikesGivenByAPI | Total Likes Added |
| LikesafterCommand | Likes After Request |
| LikesbeforeCommand | Likes Before Request |
| PlayerNickname | Player Name |
| UID | Player UID |
| status | 1 = Success |
| status | 2 = Failed |

---

# 🔥 Performance

- 250 Async Requests Per Command
- Multi Token Rotation
- Low RAM Usage
- High Speed Response
- VPS Optimized
- Fast Like Delivery

---

# 🛠 Built With

- Python
- Flask
- AsyncIO
- AioHTTP
- Requests
- PyCryptodome
- Protobuf

---

# 🧠 Encryption

This API Uses:

- AES CBC Encryption
- Protobuf Encoded Binary Requests
- Bearer Token Authentication

---

# 👨‍💻 Developer

## 📢 Telegram

<p align="left">
  <a href="https://t.me/SIAM_CODEXX">
    <img src="https://img.shields.io/badge/Telegram-SIAM CODEX-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white">
  </a>
</p>

## 🌐 Website

<p align="left">
  <a href="https://t.me/SIAM_CODEX_FILES">
    <img src="https://img.shields.io/badge/Channel-SIAM CODEX OFC-black?style=for-the-badge&logo=google-chrome&logoColor=white">
  </a>
</p>

---

# 🌐 Official Channel

https://t.me/SIAM_CODEX_FILES

---

# ⚠ Disclaimer

This project is made for educational purposes only.

The developer is not responsible for any misuse of this project.

Use at your own risk.

---

# ⭐ Support

If you like this project:

```bash
⭐ Star This Repository
🍴 Fork The Repository
📢 Share With Friends
```

---

# ❤️ Thanks For Using

<p align="center">
  MADE WITH 💣 BY SIAM CODEX
</p>
