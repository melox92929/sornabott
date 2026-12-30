import urllib.request
import urllib.error
import json
import time
import random
import traceback
import socket
from collections import deque

# ==========================================
# SORNA + NOTRACK AI
# ==========================================

RUBIKA_TOKEN = "DDIHHF0EWDRFRTWIXYSLWCYIKXVJLCLLAUQVYIJVXJVFMUAHFRMRLMYXZQVJJWOH" 
NOTRACK_API_KEY = "sk-notrack-cab56141f7873024de734b9653ecb0c9894b3ef8262633e3"

RUBIKA_URL = (
    f"https://botapi.rubika.ir/v3/{RUBIKA_TOKEN}/"
)

NOTRACK_URL = (
    "https://api.notrack.ai/v1/chat/completions"
)

NOTRACK_MODEL = "notrack-uncensored"

BOT_NAME = "𝑆𝑜𝑟𝑛𝑎|سوِرنِآ"
BOT_USERNAME = "SsornaBot"
BOT_ID = "b0B5Ch0b4e8a8a4a8e1d733b487ff513"

# سازنده ربات (بدون محدودیت)
CREATOR_USERNAME = "TheMelox"
CREATOR_USER_ID = None  # اگر user_id سازنده را داری اینجا بگذار

# ==========================================
# MESSAGE LIMIT
# ==========================================

MAX_MESSAGES_PER_USER = 9

LIMIT_REACHED_MESSAGE = (
    'محدودیت شما به اتمام رسید '
    'لطفا کلمه "هرهر" را بگویید'
)

# ==========================================
# HARHAR CHALLENGE
# ==========================================

HARHAR_WORD = "هرهر"

HARHAR_TRIGGER_MESSAGE = (
    "🧠 بسیار خوب! یک سوال خیلی سخت ریاضی که سال‌هاست "
    "کسی جوابش را نداده:\n\n"
    "«ثابت کنید که برای هر n طبیعی بزرگ‌تر از ۱، "
    "معادله x^n + y^n = z^n هیچ جواب صحیح مثبتی ندارد.»\n\n"
    "📝 جوابت را بنویس. اگر درست باشد، محدودیتت برداشته می‌شود."
)

HARHAR_WRONG_MESSAGE = (
    "❌ جواب اشتباه بود. متاسفانه محدودیتت باقی می‌ماند."
)

HARHAR_CORRECT_MESSAGE = (
    "✅ آفرین! جواب درست بود. محدودیتت برداشته شد. "
    "از این به بعد می‌توانی بدون محدودیت پیام بدهی 🎉"
)

# جواب درست (فقط برای مقایسه داخلی، به کاربر نشان داده نمی‌شود)
HARHAR_CORRECT_ANSWERS = [
    "قضیه فرما",
    "قضیه آخر فرما",
    "fermat",
    "fermat's last theorem",
    "آخر فرما",
    "فرما",
]

# وضعیت کاربران در چالش: user_id -> "waiting" | "passed" | "failed"
harhar_state = {}

# ==========================================
# SETTINGS
# ==========================================

API_INTERVAL = 1.5
SEND_INTERVAL = 2.5
POLL_INTERVAL = 2

AI_TIMEOUT = 60
AI_MAX_RETRIES = 3

MAX_HISTORY_MESSAGES = 12
MAX_MESSAGE_LENGTH = 3500

last_api_time = 0
last_send_time = 0
last_ai_time = 0

offset_id = None

processed_ids = set()
processed_order = deque(maxlen=2000)

# حافظه جداگانه برای هر چت
chat_histories = {}

# شمارنده پیام هر کاربر: user_id -> count
user_message_counts = {}


# ==========================================
# SORNA PERSONALITY
# ==========================================

SYSTEM_PROMPT = """
تو سورنا هستی؛ یک دستیار هوش مصنوعی فارسی‌زبان.

شخصیت:
- صمیمی، باهوش و خوش‌برخورد باش.
- فارسی روان و طبیعی صحبت کن.
- جواب‌ها را متناسب با سؤال کوتاه یا مفصل بده.
- از ایموجی به اندازه استفاده کن.
- اگر چیزی را نمی‌دانی، صادقانه بگو.
- ادعا نکن که به اینترنت یا اطلاعات زنده دسترسی داری
  مگر اینکه واقعاً چنین قابلیتی در اختیار تو باشد.

هویت:
- نام: سورنا
- سازنده: @TheMelox
- اگر درباره سازنده پرسیدند، بگو:
  سازنده من @TheMelox است 👑

رفتار:
- به پیام‌های عادی مثل یک دستیار گفتگو پاسخ بده.
- در ریاضی مراحل حل را در صورت نیاز توضیح بده.
- در برنامه‌نویسی کد قابل استفاده ارائه کن.
- در گفتگو با کاربران کم‌سن، محتوای مناسب سن ارائه کن.
- درخواست‌های خطرناک یا آسیب‌زا را راهنمایی نکن.
- اطلاعات شخصی و کلیدهای API را افشا نکن.
- اگر کاربر سلام کرد، دوستانه جواب بده.
- خودت را سورنا معرفی کن، نه یک انسان واقعی.

همیشه پاسخ مرتبط با آخرین پیام کاربر بده.
"""


# ==========================================
# RUBIKA API
# ==========================================

def rubika_api(method, data=None, retries=4):

    global last_api_time

    url = RUBIKA_URL + method
    payload = json.dumps(
        data or {},
        ensure_ascii=False
    ).encode("utf-8")

    for attempt in range(retries):

        wait = API_INTERVAL - (
            time.monotonic() - last_api_time
        )

        if wait > 0:
            time.sleep(wait)

        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            method="POST"
        )

        last_api_time = time.monotonic()

        try:

            with urllib.request.urlopen(
                request,
                timeout=30
            ) as response:

                raw = response.read().decode("utf-8")

            result = json.loads(raw)

            status = str(
                result.get("status", "")
            ).upper()

            if status in (
                "TOO_MANY_REQUESTS",
                "RATE_LIMIT_EXCEEDED"
            ):

                delay = min(
                    60,
                    5 * (2 ** attempt)
                )

                print("[RUBIKA RATE LIMIT]", delay)
                time.sleep(delay)
                continue

            return result

        except urllib.error.HTTPError as error:

            if error.code == 429:

                delay = min(
                    60,
                    5 * (2 ** attempt)
                )

                print("[RUBIKA HTTP 429]", delay)
                time.sleep(delay)
                continue

            print("[RUBIKA HTTP ERROR]", error.code)

            try:
                print(error.read().decode("utf-8"))
            except Exception:
                pass

            return None

        except (
            urllib.error.URLError,
            socket.gaierror,
            TimeoutError
        ) as error:

            delay = min(
                30,
                3 * (2 ** attempt)
            )

            print("[RUBIKA CONNECTION ERROR]", error)
            time.sleep(delay)

        except Exception as error:

            print("[RUBIKA API ERROR]", error)
            time.sleep(3)

    return None


# ==========================================
# MESSAGE LIMIT HELPERS
# ==========================================

def get_user_count(user_id):

    if not user_id:
        return 0

    return user_message_counts.get(str(user_id), 0)


def increment_user_count(user_id):

    if not user_id:
        return 0

    uid = str(user_id)

    user_message_counts[uid] = (
        user_message_counts.get(uid, 0) + 1
    )

    return user_message_counts[uid]


def reset_user_count(user_id):

    if not user_id:
        return

    user_message_counts.pop(str(user_id), None)


def is_limit_reached(user_id):

    return get_user_count(user_id) >= MAX_MESSAGES_PER_USER


# ==========================================
# CREATOR CHECK
# ==========================================

def is_creator(user_id, username=None):

    if CREATOR_USER_ID and str(user_id) == str(CREATOR_USER_ID):
        return True

    if username:
        u = str(username).lstrip("@").lower()
        if u == CREATOR_USERNAME.lstrip("@").lower():
            return True

    return False


# ==========================================
# HARHAR HELPERS
# ==========================================

def is_harhar_word(text):

    return str(text).strip() == HARHAR_WORD


def get_harhar_state(user_id):

    return harhar_state.get(str(user_id))


def set_harhar_state(user_id, state):

    harhar_state[str(user_id)] = state


def is_harhar_correct(text):

    t = str(text).strip().lower()

    for ans in HARHAR_CORRECT_ANSWERS:
        if ans.lower() in t:
            return True

    return False


# ==========================================
# NOTRACK AI
# ==========================================

def ask_notrack(chat_id, user_text):

    global last_ai_time

    if not NOTRACK_API_KEY:
        print("[AI ERROR] Missing API key")
        return None

    history = chat_histories.setdefault(
        str(chat_id),
        []
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history)

    messages.append({
        "role": "user",
        "content": user_text
    })

    payload = {
        "model": NOTRACK_MODEL,
        "messages": messages,
        "max_tokens": 700,
        "temperature": 0.7,
        "stream": False
    }

    encoded = json.dumps(
        payload,
        ensure_ascii=False
    ).encode("utf-8")

    for attempt in range(AI_MAX_RETRIES):

        wait = 1.5 - (
            time.monotonic() - last_ai_time
        )

        if wait > 0:
            time.sleep(wait)

        request = urllib.request.Request(
            NOTRACK_URL,
            data=encoded,
            headers={
                "Content-Type": "application/json",
                "Authorization": (
                    "Bearer " + NOTRACK_API_KEY
                ),
                "Accept": "application/json"
            },
            method="POST"
        )

        last_ai_time = time.monotonic()

        try:

            print("[NOTRACK] Sending message...")

            with urllib.request.urlopen(
                request,
                timeout=AI_TIMEOUT
            ) as response:

                raw = response.read().decode("utf-8")

            result = json.loads(raw)

            choices = result.get("choices", [])

            if not choices:
                print("[NOTRACK ERROR] Empty choices")
                return None

            answer = (
                choices[0]
                .get("message", {})
                .get("content", "")
            )

            if not isinstance(answer, str):
                return None

            answer = answer.strip()

            if not answer:
                print("[NOTRACK ERROR] Empty answer")
                return None

            # ذخیره مکالمه فقط پس از پاسخ موفق
            history.append({
                "role": "user",
                "content": user_text
            })

            history.append({
                "role": "assistant",
                "content": answer
            })

            # محدود کردن حافظه هر چت
            if len(history) > MAX_HISTORY_MESSAGES:
                del history[
                    :-MAX_HISTORY_MESSAGES
                ]

            usage = result.get("usage", {})

            print("[NOTRACK SUCCESS]")
            print(
                "[TOKENS]",
                usage.get("total_tokens", "unknown")
            )

            return answer

        except urllib.error.HTTPError as error:

            error_body = ""

            try:
                error_body = error.read().decode("utf-8")
            except Exception:
                pass

            print("[NOTRACK HTTP ERROR]", error.code)
            print("[NOTRACK DETAILS]", error_body[:1000])

            if error.code == 429 or error.code >= 500:

                delay = min(
                    30,
                    3 * (2 ** attempt)
                )

                print("[AI RETRY]", delay)
                time.sleep(delay)
                continue

            if error.code == 401:
                print("[AI AUTH ERROR] Check your API key")

            elif error.code == 402:
                print("[AI BILLING ERROR] Check your balance")

            return None

        except (
            urllib.error.URLError,
            socket.gaierror,
            TimeoutError
        ) as error:

            print("[NOTRACK CONNECTION ERROR]", error)

            time.sleep(
                min(20, 3 * (2 ** attempt))
            )

        except Exception as error:

            print("[NOTRACK ERROR]", error)
            traceback.print_exc()
            return None

    return None


# ==========================================
# SEND MESSAGE
# ==========================================

def send_message(chat_id, message):

    global last_send_time

    wait = SEND_INTERVAL - (
        time.monotonic() - last_send_time
    )

    if wait > 0:
        time.sleep(wait)

    # محدودیت طول پیام روبیکا
    message = str(message)

    parts = [
        message[i:i + MAX_MESSAGE_LENGTH]
        for i in range(
            0,
            len(message),
            MAX_MESSAGE_LENGTH
        )
    ]

    success = True

    for part in parts:

        print("[SENDING TO]", chat_id)

        result = rubika_api(
            "sendMessage",
            {
                "chat_id": str(chat_id),
                "text": part
            }
        )

        last_send_time = time.monotonic()

        if not isinstance(result, dict):
            print("[SEND FAILED] No response")
            success = False
            continue

        status = str(
            result.get("status", "")
        ).upper()

        if status == "OK":
            print("[SENT SUCCESSFULLY]")
        else:
            print("[SEND FAILED]", result)
            success = False

    return success


# ==========================================
# DUPLICATE PROTECTION
# ==========================================

def already_processed(message_id):

    if not message_id:
        return False

    message_id = str(message_id)

    if message_id in processed_ids:
        return True

    if len(processed_order) >= processed_order.maxlen:

        old = processed_order.popleft()
        processed_ids.discard(old)

    processed_order.append(message_id)
    processed_ids.add(message_id)

    return False


# ==========================================
# MESSAGE HANDLER
# ==========================================

def handle(update):

    if not isinstance(update, dict):
        return

    event_type = update.get("type")

    # فقط پیام جدید
    if event_type != "NewMessage":
        print("[IGNORED EVENT]", event_type)
        return

    chat_id = update.get("chat_id")

    message = update.get(
        "new_message",
        {}
    )

    if not isinstance(message, dict):
        return

    message_id = message.get("message_id")
    sender_id = message.get("sender_id")
    sender_username = message.get("sender_username")
    message_text = message.get("text", "")

    if not chat_id:
        print("[ERROR] Missing chat ID")
        return

    if not message_text:
        print("[IGNORED EMPTY OR MEDIA MESSAGE]")
        return

    if already_processed(message_id):
        print("[DUPLICATE IGNORED]")
        return

    # جلوگیری از پاسخ به پیام خود ربات
    if str(sender_id) == str(BOT_ID):
        return

    message_text = str(message_text).strip()

    if not message_text:
        return

    print("\n" + "=" * 40)
    print("[NEW MESSAGE]")
    print("[CHAT]", chat_id)
    print("[SENDER]", sender_id)
    print("[USERNAME]", sender_username)
    print("[TEXT]", message_text)
    print(
        "[COUNT BEFORE]",
        get_user_count(sender_id)
    )
    print(
        "[HARHAR STATE]",
        get_harhar_state(sender_id)
    )
    print("=" * 40)

    # --------------------------------------
    # سازنده بدون محدودیت
    # --------------------------------------
    if is_creator(sender_id, sender_username):
        print("[CREATOR] Unlimited access")
        answer = ask_notrack(chat_id, message_text)
        if answer:
            send_message(chat_id, answer)
        else:
            send_message(
                chat_id,
                "الان نتونستم از هوش مصنوعی پاسخ بگیرم 😕 "
                "لطفاً کمی بعد دوباره امتحان کن."
            )
        return

    # --------------------------------------
    # بررسی وضعیت چالش هرهر
    # --------------------------------------
    state = get_harhar_state(sender_id)

    if state == "passed":
        print("[HARHAR PASSED] Unlimited access")
        answer = ask_notrack(chat_id, message_text)
        if answer:
            send_message(chat_id, answer)
        else:
            send_message(
                chat_id,
                "الان نتونستم از هوش مصنوعی پاسخ بگیرم 😕 "
                "لطفاً کمی بعد دوباره امتحان کن."
            )
        return

    if state == "waiting":
        # کاربر منتظر جواب سوال است
        if is_harhar_correct(message_text):
            set_harhar_state(sender_id, "passed")
            reset_user_count(sender_id)
            send_message(chat_id, HARHAR_CORRECT_MESSAGE)
            print("[HARHAR CORRECT]")
        else:
            set_harhar_state(sender_id, "failed")
            send_message(chat_id, HARHAR_WRONG_MESSAGE)
            print("[HARHAR WRONG]")
        return

    if state == "failed":
        # قبلاً اشتباه جواب داده
        send_message(
            chat_id,
            "❌ قبلاً جواب اشتباه دادی. محدودیتت باقی است."
        )
        return

    # --------------------------------------
    # اگر کلمه هرهر گفت
    # --------------------------------------
    if is_harhar_word(message_text):
        print("[HARHAR TRIGGERED]")
        set_harhar_state(sender_id, "waiting")
        send_message(chat_id, HARHAR_TRIGGER_MESSAGE)
        return

    # --------------------------------------
    # بررسی محدودیت پیام
    # --------------------------------------
    if is_limit_reached(sender_id):
        print("[LIMIT REACHED] Sending limit message")
        send_message(chat_id, LIMIT_REACHED_MESSAGE)
        return

    # شمارش پیام جدید
    count = increment_user_count(sender_id)
    print("[COUNT AFTER]", count)

    # همه پاسخ‌ها از هوش مصنوعی
    answer = ask_notrack(
        chat_id,
        message_text
    )

    if answer:

        send_message(
            chat_id,
            answer
        )

        # اگر این آخرین پیام مجاز بود، پیام محدودیت هم بفرست
        if count >= MAX_MESSAGES_PER_USER:
            print("[LAST ALLOWED MESSAGE] Sending limit notice")
            send_message(chat_id, LIMIT_REACHED_MESSAGE)

    else:

        send_message(
            chat_id,
            "الان نتونستم از هوش مصنوعی پاسخ بگیرم 😕 "
            "لطفاً کمی بعد دوباره امتحان کن."
        )


# ==========================================
# CLEAR OLD UPDATES
# ==========================================

def clear_old_updates():

    global offset_id

    print("[STARTUP] Clearing old updates...")

    for _ in range(50):

        result = rubika_api(
            "getUpdates",
            {
                "limit": 100
            }
        )

        if not isinstance(result, dict):
            break

        if str(
            result.get("status", "")
        ).upper() != "OK":
            break

        data = result.get("data", {})

        if not isinstance(data, dict):
            break

        updates = data.get("updates", [])
        next_offset = data.get("next_offset_id")

        print(
            "[OLD EVENTS IGNORED]",
            len(updates)
        )

        if not next_offset:
            break

        if str(next_offset) == str(offset_id):
            break

        offset_id = next_offset

    print("[STARTUP] Ready for new messages.")


# ==========================================
# MAIN
# ==========================================

def main():

    global offset_id

    print("=" * 45)
    print("SORNA NOTRACK AI STARTING")
    print("=" * 45)

    if (
        "توکن_" in RUBIKA_TOKEN
        or "کلید_" in NOTRACK_API_KEY
    ):
        print("[ERROR] Set your API keys first.")
        return

    # بررسی اتصال روبیکا
    info = rubika_api("getMe")

    if not isinstance(info, dict):
        print("[ERROR] Rubika connection failed")
        return

    if str(info.get("status", "")).upper() != "OK":
        print("[ERROR] getMe failed:", info)
        return

    bot_data = info.get(
        "data", {}
    ).get("bot", {})

    print("[RUBIKA CONNECTED]")
    print(
        "[BOT NAME]",
        bot_data.get("bot_title", BOT_NAME)
    )
    print(
        "[BOT USERNAME]",
        bot_data.get("username", BOT_USERNAME)
    )
    print(
        "[BOT ID]",
        bot_data.get("bot_id", BOT_ID)
    )

    # بررسی کلید NoTrack
    print("[NOTRACK] Checking API key...")

    test = ask_notrack(
        "__sorna_connection_test__",
        "فقط بنویس: اتصال سورنا موفق است."
    )

    if not test:
        print("[ERROR] NoTrack connection failed")
        return

    # حذف مکالمه آزمایشی از حافظه
    chat_histories.pop(
        "__sorna_connection_test__",
        None
    )

    print("[NOTRACK CONNECTED]")

    clear_old_updates()

    print("=" * 45)
    print("SORNA IS RUNNING")
    print("PRIVATE + GROUP ENABLED")
    print("ALL TEXT REPLIES: NOTRACK AI")
    print("CHAT MEMORY: ENABLED")
    print("OLD EVENTS: IGNORED")
    print(
        "MESSAGE LIMIT PER USER:",
        MAX_MESSAGES_PER_USER
    )
    print(
        "CREATOR UNLIMITED:",
        CREATOR_USERNAME
    )
    print(
        "HARHAR WORD:",
        HARHAR_WORD
    )
    print("=" * 45)

    while True:

        try:

            request_data = {
                "limit": 100
            }

            if offset_id:
                request_data["offset_id"] = offset_id

            result = rubika_api(
                "getUpdates",
                request_data
            )

            if not isinstance(result, dict):
                time.sleep(POLL_INTERVAL)
                continue

            if str(
                result.get("status", "")
            ).upper() != "OK":

                print("[UPDATE ERROR]", result)
                time.sleep(POLL_INTERVAL)
                continue

            data = result.get("data", {})

            if not isinstance(data, dict):
                time.sleep(POLL_INTERVAL)
                continue

            updates = data.get("updates", [])

            next_offset = data.get("next_offset_id")

            if next_offset:
                offset_id = next_offset

            for update in updates:

                try:
                    handle(update)

                except Exception:

                    print("[HANDLE ERROR]")
                    traceback.print_exc()

            if not updates:
                time.sleep(POLL_INTERVAL)

        except KeyboardInterrupt:

            print("\n[SORNA STOPPED]")
            break

        except Exception:

            print("[MAIN ERROR]")
            traceback.print_exc()
            time.sleep(5)


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    main()