# -*- coding: utf-8 -*-
"""
=====================================================================
 FF LIKE API  —  SIAM CODEX
 Credit : SIAM CODEX   |   TG : https://t.me/SIAM_CODEXX
 Channel: https://t.me/SIAM_CODEX_FILES
---------------------------------------------------------------------
 Endpoints
   GET/POST /like?uid=&key=[&server_name=BD]
   GET/POST /check?key=
   GET/POST /gen?key=MASTER&limit=&daily=&expiry=&name=
   GET/POST /remove?key=MASTER&target=
   GET/POST /keys?key=MASTER
   GET/POST /history?key=
   GET      /health
=====================================================================
"""
import os
import json
import time
import base64
import binascii
import asyncio
import random
import string
import urllib3
from datetime import datetime, timedelta, timezone

import requests
import aiohttp
from flask import Flask, request, jsonify
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from google.protobuf.json_format import MessageToJson
from google.protobuf.message import DecodeError

import like_pb2
import like_count_pb2
import uid_generator_pb2

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# =====================================================================
# CONFIG
# =====================================================================
MASTER_KEY     = os.getenv("MASTER_KEY", "SIAM_KEY")
GITHUB_TOKEN   = os.getenv("GITHUB_TOKEN", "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")
GITHUB_REPO    = os.getenv("GITHUB_REPO", "Siam-codex/Siam-like-api-shop")          # e.g. user/repo
GITHUB_BRANCH  = os.getenv("GITHUB_BRANCH", "main")

KEY_FILE       = os.getenv("KEY_FILE", "key.json")
HISTORY_FILE   = os.getenv("HISTORY_FILE", "history.json")

LIKES_PER_USE  = int(os.getenv("LIKES_PER_USE", "220"))
HISTORY_KEEP   = 50          # max entries stored per key
HISTORY_SHOW   = 10          # entries returned by /history

AES_KEY = b'Yg&tc%DEuh6%Zc^8'
AES_IV  = b'6oyZDr22E3ychjM%'

DHAKA_TZ   = timezone(timedelta(hours=6))
RESET_HOUR = 3
RESET_MIN  = 55

CREATE_BY  = "SIAM KEY SHOP BOT"
CREDIT     = "SIAM_CODEXX"
CHANNEL    = "https://t.me/SIAM_CODEX_FILES"


# =====================================================================
# TIME HELPERS  (Asia/Dhaka  UTC+6)
# =====================================================================
def dhaka_now() -> datetime:
    return datetime.now(DHAKA_TZ)


def fmt_dt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") + " Asia/Dhaka"


def logical_day() -> str:
    """Current 'usage day'. Resets at 03:55 AM Dhaka time."""
    now = dhaka_now()
    if now.hour < RESET_HOUR or (now.hour == RESET_HOUR and now.minute < RESET_MIN):
        now = now - timedelta(days=1)
    return now.strftime("%Y-%m-%d")


def _to_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


# =====================================================================
# STORAGE LAYER  (GitHub API  <->  local file)
# =====================================================================
def _gh_enabled() -> bool:
    return bool(GITHUB_TOKEN and GITHUB_REPO)


def _gh_headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _gh_read(path):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
    r = requests.get(url, headers=_gh_headers(),
                     params={"ref": GITHUB_BRANCH}, timeout=20)
    if r.status_code == 404:
        return {}
    r.raise_for_status()
    raw = base64.b64decode(r.json()["content"]).decode("utf-8")
    return json.loads(raw) if raw.strip() else {}


def _gh_write(path, data):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{path}"
    sha = None
    r = requests.get(url, headers=_gh_headers(),
                     params={"ref": GITHUB_BRANCH}, timeout=20)
    if r.status_code == 200:
        sha = r.json().get("sha")

    payload = {
        "message": f"SIAM CODEX: update {path}",
        "content": base64.b64encode(
            json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
        ).decode("utf-8"),
        "branch": GITHUB_BRANCH,
    }
    if sha:
        payload["sha"] = sha

    r = requests.put(url, headers=_gh_headers(), json=payload, timeout=20)
    r.raise_for_status()
    return True


def load_store(path):
    """Load a shared JSON store (key.json / history.json)."""
    try:
        if _gh_enabled():
            return _gh_read(path) or {}
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f) or {}
    except Exception as e:
        app.logger.error(f"load_store({path}) error: {e}")
    return {}


def save_store(path, data):
    """Persist a shared JSON store."""
    try:
        if _gh_enabled():
            return _gh_write(path, data)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        app.logger.error(f"save_store({path}) error: {e}")
        return False


# ------------------------- token loader ------------------------------
_token_cache = {"server": None, "ts": 0, "data": None}
_TOKEN_TTL = 60


def _token_filename(server_name: str) -> str:
    if server_name == "IND":
        return "token_ind.json"
    if server_name in {"BR", "US", "SAC", "NA"}:
        return "token_br.json"
    return "token_bd.json"


def _token_entry_to_str(entry) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return entry.get("token") or entry.get("jwt") or ""
    return ""


def _read_token_file(server_name: str):
    fname = _token_filename(server_name)
    data = None
    if _gh_enabled():
        try:
            data = _gh_read(fname)
        except Exception:
            data = None
    if not data:
        try:
            with open(fname, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
    if isinstance(data, dict):
        data = data.get("tokens", [])
    if not isinstance(data, list):
        data = []
    return [t for t in (_token_entry_to_str(x) for x in data) if t]


def load_tokens(server_name: str):
    now = time.time()
    if (_token_cache["data"] and _token_cache["server"] == server_name
            and now - _token_cache["ts"] < _TOKEN_TTL):
        return _token_cache["data"]
    tokens = _read_token_file(server_name)
    _token_cache.update({"server": server_name, "ts": now, "data": tokens})
    return tokens


# =====================================================================
# KEY HELPERS
# =====================================================================
def key_expiry_info(rec: dict):
    raw = str(rec.get("expiry_date") or "Lifetime").strip()
    if raw.lower() in ("", "lifetime", "none", "0", "null"):
        return {"expiry_date": "Lifetime", "days_left": None, "expired": False}
    try:
        exp_d = datetime.strptime(raw, "%Y-%m-%d").date()
    except Exception:
        return {"expiry_date": raw, "days_left": None, "expired": False}

    days_left = (dhaka_now().date() - exp_d).days * -1
    return {"expiry_date": raw, "days_left": days_left, "expired": days_left < 0}


def _reset_daily_if_needed(rec: dict) -> bool:
    today = logical_day()
    if rec.get("last_reset_day") != today:
        rec["daily_used"] = 0
        rec["last_reset_day"] = today
        return True
    return False


def key_public(name: str, rec: dict):
    exp = key_expiry_info(rec)
    total_limit = _to_int(rec.get("total_limit"))
    total_used = _to_int(rec.get("total_used"))
    daily_limit = _to_int(rec.get("daily_limit"))
    daily_used = _to_int(rec.get("daily_used"))
    return {
        "key": name,
        "total": f"{total_used}/{total_limit}",
        "daily": f"{daily_used}/{daily_limit}",
        "total_limit": total_limit,
        "total_used": total_used,
        "daily_limit": daily_limit,
        "daily_used": daily_used,
        "remain_total": max(total_limit - total_used, 0),
        "remain_daily": max(daily_limit - daily_used, 0),
        "expiry_date": exp["expiry_date"],
        "days_left": exp["days_left"],
        "expired": exp["expired"],
        "created_at": rec.get("created_at", ""),
        "Credit": rec.get("Credit", CREDIT),
        "Channel": rec.get("Channel", CHANNEL),
        "status": "expired" if exp["expired"] else (
            "exhausted" if total_used >= total_limit or daily_used >= daily_limit else "active"
        ),
    }


def add_history(key_name: str, uid: str, status: str, likes_sent: int):
    hist = load_store(HISTORY_FILE)
    if not isinstance(hist, dict):
        hist = {}
    entries = hist.get(key_name) or []
    entries.insert(0, {
        "key": key_name,
        "uid": str(uid),
        "time": fmt_dt(dhaka_now()),
        "status": status,
        "likes_sent": int(likes_sent),
    })
    hist[key_name] = entries[:HISTORY_KEEP]
    save_store(HISTORY_FILE, hist)


# =====================================================================
# FREE FIRE CRYPTO / PROTOBUF
# =====================================================================
def encrypt_message(plaintext: bytes) -> str:
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return binascii.hexlify(cipher.encrypt(pad(plaintext, AES.block_size))).decode()


def build_uid_proto(uid: str) -> bytes:
    m = uid_generator_pb2.uid_generator()
    m.saturn_ = int(uid)
    m.garena = 1
    return m.SerializeToString()


def build_like_proto(uid: str, region: str) -> bytes:
    m = like_pb2.like()
    m.uid = int(uid)
    m.region = region
    return m.SerializeToString()


def enc_uid(uid: str) -> str:
    return encrypt_message(build_uid_proto(uid))


def _base_url(server_name: str) -> str:
    if server_name == "IND":
        return "https://client.ind.freefiremobile.com"
    if server_name in {"BR", "US", "SAC", "NA"}:
        return "https://client.us.freefiremobile.com"
    return "https://clientbp.ppmainecoonghj.com"


def _headers(token: str):
    return {
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_Z01QD Build/PI)",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Expect": "100-continue",
        "X-Unity-Version": "2018.4.11f1",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB55",
    }


def decode_protobuf(binary: bytes):
    try:
        info = like_count_pb2.Info()
        info.ParseFromString(binary)
        return info
    except DecodeError as e:
        app.logger.error(f"protobuf decode error: {e}")
        return None
    except Exception as e:
        app.logger.error(f"protobuf decode error: {e}")
        return None


def fetch_profile(encrypted_uid: str, server_name: str, token: str):
    try:
        url = _base_url(server_name) + "/GetPlayerPersonalShow"
        r = requests.post(url, data=bytes.fromhex(encrypted_uid),
                          headers=_headers(token), verify=False, timeout=25)
        if r.status_code != 200:
            app.logger.error(f"GetPlayerPersonalShow -> {r.status_code}")
            return None
        return decode_protobuf(r.content)
    except Exception as e:
        app.logger.error(f"fetch_profile error: {e}")
        return None


def info_fields(info):
    """Return (likes, uid, nickname) from a like_count_pb2.Info."""
    try:
        js = json.loads(MessageToJson(info))
    except Exception:
        return 0, 0, ""
    ai = js.get("AccountInfo", {}) or {}
    likes = _to_int(ai.get("Likes", 0))
    puid = _to_int(ai.get("UID", 0))
    nick = str(ai.get("PlayerNickname", "") or "")
    return likes, puid, nick


# =====================================================================
# ASYNC LIKE BLAST
# =====================================================================
async def _post_one(session, url, edata, token):
    try:
        async with session.post(url, data=edata, headers=_headers(token),
                                timeout=aiohttp.ClientTimeout(total=25)) as resp:
            return resp.status
    except Exception:
        return None


async def _blast(edata, tokens, url):
    connector = aiohttp.TCPConnector(limit=120, ssl=False)
    timeout = aiohttp.ClientTimeout(total=40)
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [
            _post_one(session, url, edata, tokens[i % len(tokens)])
            for i in range(LIKES_PER_USE)
        ]
        return await asyncio.gather(*tasks, return_exceptions=True)


def send_likes_bulk(uid: str, server_name: str):
    tokens = load_tokens(server_name)
    if not tokens:
        raise Exception(f"No JWT tokens configured for server {server_name}")

    edata = bytes.fromhex(encrypt_message(build_like_proto(uid, server_name)))
    url = _base_url(server_name) + "/LikeProfile"
    asyncio.run(_blast(edata, tokens, url))


def run_like_flow(uid: str, server_name: str):
    """Full like cycle. Returns dict. Raises on failure."""
    tokens = load_tokens(server_name)
    if not tokens:
        raise Exception(f"No JWT tokens configured for server {server_name}")

    encrypted = enc_uid(uid)

    before = fetch_profile(encrypted, server_name, tokens[0])
    if before is None:
        raise Exception("Failed to fetch profile BEFORE likes")

    before_likes, _, _ = info_fields(before)

    send_likes_bulk(uid, server_name)

    after = fetch_profile(encrypted, server_name, tokens[0])
    if after is None:
        raise Exception("Failed to fetch profile AFTER likes")

    after_likes, player_uid, nickname = info_fields(after)
    gained = max(after_likes - before_likes, 0)

    return {
        "before_likes": before_likes,
        "after_likes": after_likes,
        "gained": gained,
        "player_uid": player_uid,
        "nickname": nickname,
    }


# =====================================================================
# REQUEST HELPERS
# =====================================================================
def _arg(name, default=""):
    if name in request.args:
        return request.args.get(name)
    if request.is_json:
        body = request.get_json(silent=True) or {}
        if name in body:
            return body[name]
    if name in request.form:
        return request.form.get(name)
    return default


@app.after_request
def _cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


# =====================================================================
# ROUTES
# =====================================================================
@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "SIAM CODEX FF LIKE API",
        "credit": CREDIT,
        "channel": CHANNEL,
        "likes_per_use": LIKES_PER_USE,
        "storage": "github" if _gh_enabled() else "local",
        "time": fmt_dt(dhaka_now()),
    })


# ------------------------------------------------------------------ /like
@app.route("/like", methods=["GET", "POST"])
def api_like():
    uid = str(_arg("uid", "")).strip()
    key_name = str(_arg("key", "")).strip()
    server_name = str(_arg("server_name", "BD") or "BD").strip().upper()

    if not uid or not key_name:
        return jsonify({"error": "uid and key are required"}), 400

    # ---- key exists -------------------------------------------------
    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict) or key_name not in keys:
        return jsonify({"error": "Invalid Key"}), 404

    rec = keys[key_name]

    # ---- daily auto-reset ------------------------------------------
    if _reset_daily_if_needed(rec):
        keys[key_name] = rec
        save_store(KEY_FILE, keys)

    # ---- expiry -----------------------------------------------------
    exp = key_expiry_info(rec)
    if exp["expired"]:
        return jsonify({
            "error": "Key Expired",
            "expiry_date": exp["expiry_date"],
            "days_left": exp["days_left"],
        }), 403

    # ---- limits -----------------------------------------------------
    total_limit = _to_int(rec.get("total_limit"))
    total_used = _to_int(rec.get("total_used"))
    daily_limit = _to_int(rec.get("daily_limit"))
    daily_used = _to_int(rec.get("daily_used"))

    if total_used >= total_limit:
        return jsonify({
            "error": "Total Limit Reached",
            "total": f"{total_used}/{total_limit}",
        }), 403

    if daily_used >= daily_limit:
        return jsonify({
            "error": "Daily Limit Reached",
            "daily": f"{daily_used}/{daily_limit}",
        }), 403

    # ---- UID validation (do NOT cut limit if invalid) ---------------
    if not (uid.isdigit() and 6 <= len(uid) <= 12):
        return jsonify({"error": "Invalid UID (must be 6-12 digits)"}), 400

    # ---- blast likes ------------------------------------------------
    try:
        result = run_like_flow(uid, server_name)
    except Exception as e:
        app.logger.error(f"like flow error: {e}")
        add_history(key_name, uid, "Failed", 0)
        return jsonify({"error": str(e), "status": 2}), 502

    gained = result["gained"]

    if gained <= 0:
        add_history(key_name, uid, "Failed", 0)
        return jsonify({
            "status": 2,
            "error": "No likes were registered (tokens may be invalid/expired)",
            "likes_sent": 0,
            "total": f"{total_used}/{total_limit}",
            "daily": f"{daily_used}/{daily_limit}",
            "remain_total": total_limit - total_used,
            "remain_daily": daily_limit - daily_used,
        }), 200

    # ---- consume 1 USE ---------------------------------------------
    total_used += 1
    daily_used += 1
    rec["total_used"] = total_used
    rec["daily_used"] = daily_used
    rec["last_used_at"] = fmt_dt(dhaka_now())
    keys[key_name] = rec
    save_store(KEY_FILE, keys)

    add_history(key_name, uid, "Success", gained)

    return jsonify({
        "status": 1,
        "likes_sent": gained,
        "likes_per_use": LIKES_PER_USE,
        "uid": uid,
        "player_uid": result["player_uid"],
        "player_nickname": result["nickname"],
        "likes_before": result["before_likes"],
        "likes_after": result["after_likes"],
        "total": f"{total_used}/{total_limit}",
        "daily": f"{daily_used}/{daily_limit}",
        "remain_total": total_limit - total_used,
        "remain_daily": daily_limit - daily_used,
        "expiry_date": exp["expiry_date"],
        "days_left": exp["days_left"],
    })


# ----------------------------------------------------------------- /check
@app.route("/check", methods=["GET", "POST"])
def api_check():
    key_name = str(_arg("key", "")).strip()
    if not key_name:
        return jsonify({"error": "key is required"}), 400

    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict) or key_name not in keys:
        return jsonify({"error": "Invalid Key"}), 404

    rec = keys[key_name]
    if _reset_daily_if_needed(rec):
        keys[key_name] = rec
        save_store(KEY_FILE, keys)

    return jsonify(key_public(key_name, rec))


# ------------------------------------------------------------------- /gen
@app.route("/gen", methods=["GET", "POST"])
def api_gen():
    if str(_arg("key", "")).strip() != MASTER_KEY:
        return jsonify({"error": "Unauthorized"}), 401

    name = str(_arg("name", "")).strip()
    if not name:
        name = "SIAM-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

    if len(name) > 40:
        return jsonify({"error": "Key name too long (max 40)"}), 400

    limit  = _to_int(_arg("limit", "150"), 150)
    daily  = _to_int(_arg("daily", "50"), 50)
    expiry = str(_arg("expiry", "30")).strip().lower()

    if limit <= 0 or daily <= 0:
        return jsonify({"error": "limit & daily must be > 0"}), 400
    if daily > limit:
        daily = limit

    today = dhaka_now().date()
    if expiry in ("0", "lifetime", "life", "none", ""):
        expiry_date = "Lifetime"
    else:
        days = _to_int(expiry, 30)
        if days <= 0:
            expiry_date = "Lifetime"
        else:
            expiry_date = (today + timedelta(days=days)).strftime("%Y-%m-%d")

    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict):
        keys = {}
    if name in keys:
        return jsonify({"error": "Key already exists"}), 409

    keys[name] = {
        "total_limit": limit,
        "total_used": 0,
        "daily_limit": daily,
        "daily_used": 0,
        "created_by": CREATE_BY,
        "created_at": fmt_dt(dhaka_now()),
        "Credit": CREDIT,
        "Channel": CHANNEL,
        "expiry_date": expiry_date,
        "last_reset_day": logical_day(),
    }
    save_store(KEY_FILE, keys)

    return jsonify({
        "status": "created",
        **key_public(name, keys[name]),
    })


# ---------------------------------------------------------------- /remove
@app.route("/remove", methods=["GET", "POST"])
def api_remove():
    if str(_arg("key", "")).strip() != MASTER_KEY:
        return jsonify({"error": "Unauthorized"}), 401

    target = str(_arg("target", "")).strip()
    if not target:
        return jsonify({"error": "target is required"}), 400

    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict) or target not in keys:
        return jsonify({"error": "Key not found"}), 404

    keys.pop(target, None)
    save_store(KEY_FILE, keys)

    return jsonify({"status": "removed", "key": target})


# ------------------------------------------------------------------ /keys
@app.route("/keys", methods=["GET", "POST"])
def api_keys():
    if str(_arg("key", "")).strip() != MASTER_KEY:
        return jsonify({"error": "Unauthorized"}), 401

    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict):
        keys = {}

    out = []
    for name, rec in keys.items():
        out.append(key_public(name, rec))

    out.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return jsonify({"count": len(out), "keys": out})


# --------------------------------------------------------------- /history
@app.route("/history", methods=["GET", "POST"])
def api_history():
    key_name = str(_arg("key", "")).strip()
    if not key_name:
        return jsonify({"error": "key is required"}), 400

    keys = load_store(KEY_FILE)
    if not isinstance(keys, dict) or key_name not in keys:
        return jsonify({"error": "Invalid Key"}), 404

    hist = load_store(HISTORY_FILE)
    entries = (hist.get(key_name) if isinstance(hist, dict) else []) or []

    return jsonify({
        "key": key_name,
        "count": len(entries[:HISTORY_SHOW]),
        "history": entries[:HISTORY_SHOW],
    })


# =====================================================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")),
            debug=bool(os.getenv("DEBUG")), use_reloader=False)
