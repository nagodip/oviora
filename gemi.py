from flask import Flask, request, jsonify
from datetime import datetime, timedelta
from threading import Timer, Thread, Lock
import time, json, os

import firebase_admin
from firebase_admin import credentials, db, messaging
from groq import Groq
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)

FIREBASE_JSON = "pro.json"
FIREBASE_DB_URL = "https://oviora-93956-default-rtdb.firebaseio.com/"
LOCAL_JSON = "users_data.json"

# ⚠️ आपकी सुरक्षित Groq API Key
GROQ_API_KEY = "XXXXXXXXXXXXXXXX--api-XXXXXXXXXXXXXX"
groq_client = Groq(api_key=GROQ_API_KEY)

active_timers = set()
json_lock = Lock()

cred = credentials.Certificate(FIREBASE_JSON)
firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_DB_URL})

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log(title, msg=""):
    print("\n" + "=" * 60, flush=True)
    print(f"[{now()}] {title}", flush=True)
    if msg: print(msg, flush=True)
    print("=" * 60, flush=True)

def email_key(email):
    return email.lower().strip()

# ==========================================
# 💾 LOCAL JSON USER TRACKING FUNCTIONS
# ==========================================
def _load_users_internal():
    if not os.path.exists(LOCAL_JSON):
        return {"users": {}}
    try:
        with open(LOCAL_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        return {"users": {}}

def _save_users_internal(data):
    with open(LOCAL_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def save_login_local(user_name, user_email, uid):
    with json_lock:
        data = _load_users_internal()
        users = data["users"]
        key = email_key(user_email)

        if key not in users:
            users[key] = {
                "userName": user_name,
                "userEmail": user_email,
                "firstLoginAt": now(),
                "lastLoginAt": now(),
                "loginCount": 1,
                "welcomePushSent": False,
                "welcomePushSentAt": None,
                "devices": [uid]
            }
            is_new = True
        else:
            users[key]["lastLoginAt"] = now()
            users[key]["loginCount"] += 1
            if uid not in users[key]["devices"]:
                users[key]["devices"].append(uid)
            is_new = False

        _save_users_internal(data)
        return is_new, users[key]["welcomePushSent"]

def calculate_expected_date(last_date_str, cycle_length):
    try:
        last_date = datetime.strptime(last_date_str, "%Y-%m-%d")
        expected = last_date + timedelta(days=int(cycle_length))
        return expected.strftime("%Y-%m-%d")
    except:
        return None

# ==========================================
# 🧠 SMART AGENTIC WORKFLOW WITH DYNAMIC TIMING
# ==========================================
def run_ai_health_check(trigger_time="Manual"):
    """
    कोर AI फ़ंक्शन: यूज़र्स के लिए शुद्ध Hinglish में केयरिंग मैसेजेस जनरेट करता है।
    """
    try:
        users_data = db.reference("users").get()
        if not users_data: 
            log("AI AGENT SYSTEM", "No users found in database.")
            return
        today_date = datetime.now().strftime("%Y-%m-%d")

        for uid, udata in users_data.items():
            if not isinstance(udata, dict) or "deviceToken" not in udata: continue
            
            user_name = udata.get("name", "User")
            health_profile = udata.get("health_profile", {})
            last_period = health_profile.get("last_period_date")
            cycle_length = health_profile.get("cycle_length", 28)
            
            expected_date = calculate_expected_date(last_period, cycle_length) if last_period else None
            
            is_period_window = False
            if expected_date:
                try:
                    exp_dt = datetime.strptime(expected_date, "%Y-%m-%d")
                    today_dt = datetime.strptime(today_date, "%Y-%m-%d")
                    day_diff = (exp_dt - today_dt).days
                    if -1 <= day_diff <= 3: 
                        is_period_window = True
                except:
                    pass

            # 🛠️ स्मार्ट टाइमिंग लॉजिक (मैनुअल टेस्टिंग ट्रिगर इसे बाईपास करेगा)
            if "Manual" not in trigger_time: 
                if not is_period_window: 
                    if "06:00 PM" not in trigger_time: 
                        log("AI TIMING SKIP", f"Skipping {user_name} for {trigger_time} (Normal Day - Evening Only)")
                        continue

            # 🛡️ सेफ इनर ट्राई-एक्सेप्ट ब्लॉक ताकि खराब टोकन लूप न तोड़े
            try:
                log("AI AGENT PROCESSING", f"Analyzing User: {user_name} | Mode: {'🔴 Period Window' if is_period_window else '🟢 Normal Day'} | Trigger: {trigger_time}")

                # 🚀 अपडेटेड हिंग्लिश प्रॉम्ट (Strict Instructions for Llama 3.3)
                system_prompt = f"""
                आप 'Oviora' की एक अत्यंत समझदार और सहानुभूतिपूर्ण महिला स्वास्थ्य सहायक हैं।
                आज की तारीख {today_date} है। करंट ट्रिगर: {trigger_time}।
                यूज़र का नाम {user_name} है। 
                स्थिति: {'पीरियड के दिन नज़दीक हैं या चल रहे हैं' if is_period_window else 'नॉर्मल दिन हैं'}।
                
                नियम (CRITICAL LANGUAGE RULES):
                1. एक सच्ची सहेली की तरह बात करें।
                2. भाषा का नियम: आपको केवल और केवल 'Hinglish' भाषा का उपयोग करना है। यानी हिंदी के शब्द होने चाहिए लेकिन अक्षरों के लिए English (Latin) alphabet का प्रयोग करना है। देवनागरी लिपि (हिंदी फॉन्ट जैसे "आप कैसे हैं") का प्रयोग बिल्कुल नहीं करना है।
                   - सही उदाहरण: "Hi {user_name}, aap aaj kaisa feel kar rahe ho? Thakan ya pain to nahi haina?"
                   - गलत उदाहरण: "नमस्ते {user_name}, आप आज कैसा महसूस कर रहे हैं?"
                3. अगर नॉर्मल दिन हैं और शाम ({trigger_time}) का समय है, तो बस उनके पूरे दिन का हालचाल पूछें या कोई लाइट फीडबैक लें (जैसे मूड, थकान)।
                4. अगर पीरियड विंडो है, तो उनके दर्द, क्रैम्प्स, मूड स्विंग्स या हॉट वॉटर बैग की ज़रूरत के बारे में पूछें।
                5. टेस्टिंग मोड (Manual) में एक छोटा, प्यारा, रिलेटेबल और केयरिंग चेक-इन मैसेज हिंग्लिश में जनरेट करें।
                
                सिर्फ एक JSON उत्तर दें:
                {{
                    "should_send": true,
                    "title": "Oviora Care",
                    "message": "Hinglish (Hindi written in English alphabets) me ek bahut hi pyara, personal aur chota message jo unki situation se match kare."
                }}
                
                User Data: {json.dumps(udata)}
                """

                completion = groq_client.chat.completions.create(
                    messages=[{"role": "system", "content": system_prompt}],
                    model="llama-3.3-70b-versatile",
                    response_format={"type": "json_object"} 
                )
                
                ai_decision = json.loads(completion.choices[0].message.content)

                if ai_decision.get("should_send"):
                    title = ai_decision.get("title", "Oviora Care")
                    message = ai_decision.get("message")
                    
                    # DB में सेव करें
                    notif_ref = db.reference(f"users/{uid}/notifications").push()
                    notif_ref.set({
                        "title": title, 
                        "body": message, 
                        "time": int(time.time() * 1000), 
                        "ai_trigger_type": trigger_time,
                        "day_type": "Period Mode" if is_period_window else "Normal Mode"
                    })

                    # FCM पुश भेजें
                    device_token = udata.get("deviceToken")
                    if device_token:
                        try:
                            fcm_msg = messaging.Message(
                                token=device_token,
                                notification=messaging.Notification(title=title, body=message),
                                android=messaging.AndroidConfig(
                                    priority='high', 
                                    notification=messaging.AndroidNotification(
                                        sound='default',
                                        icon='ic_notification'
                                    )
                                ),
                                data={'type': 'ai_health_check', 'notif_id': notif_ref.key}
                            )
                            messaging.send(fcm_msg)
                            log("NOTIFICATION SENT SUCCESSFULLY", f"To: {user_name} | Msg: {message}")
                        except Exception as fcm_err:
                            log("FCM SEND FAILURE", f"Could not send to {user_name} ({uid}): {str(fcm_err)}")

            except Exception as user_err:
                log("USER EVALUATION ERROR", f"Failed to generate for user {user_name}: {str(user_err)}")

    except Exception as e:
        log("AI AGENT CRITICAL ERROR", str(e))

@app.route("/run_ai_agent", methods=["POST"])
def manual_run_ai_agent():
    # यह बटन तुरंत समय की सीमाओं को तोड़कर सबको हिंग्लिश मैसेज भेजेगा
    run_ai_health_check(trigger_time="Manual Testing Trigger")
    return jsonify({"status": "success", "message": "Testing Notification Sent to Eligible Users!"})

# ==========================================
# 📊 LIVE DASHBOARD
# ==========================================
@app.route("/")
def home():
    today = datetime.now().strftime("%Y-%m-%d")
    try: fb_users = db.reference("users").get() or {}
    except: fb_users = {}

    rows = ""
    for uid, udata in fb_users.items():
        if not isinstance(udata, dict): continue
        
        name = udata.get('name', 'Unknown')
        email = udata.get('email', 'N/A')
        health = udata.get('health_profile', {})
        logs = udata.get('daily_logs', {})
        
        last_period = health.get('last_period_date', 'Not Set')
        cycle = health.get('cycle_length', 28)
        expected_date = calculate_expected_date(last_period, cycle) if last_period != 'Not Set' else 'Unknown'
        
        todays_log = logs.get(today, {})
        mood = todays_log.get('mood', 'No Log')
        mood_badge = f"<span class='badge-yes' style='background:#8b5cf6'>{mood.upper()}</span>" if mood != 'No Log' else "<span class='badge-no'>No Log</span>"
        
        status = "🟢 Normal Days"
        schedule_mode = "🕒 Evening Only (6 PM)"
        
        if expected_date and expected_date != "Unknown":
            try:
                exp_dt = datetime.strptime(expected_date, "%Y-%m-%d")
                today_dt = datetime.strptime(today, "%Y-%m-%d")
                day_diff = (exp_dt - today_dt).days
                if -1 <= day_diff <= 3:
                    status = "🔴 PERIOD WINDOW"
                    schedule_mode = "⚡ Intensive Care (4x Daily)"
            except: pass

        rows += f"""
        <tr>
            <td style="font-weight:bold; color:#e2e8f0;">{name}</td>
            <td style="color:#94a3b8; font-size: 13px;">{email}</td>
            <td style="font-weight:bold; color:{'#f43f5e' if 'PERIOD' in status else '#10b981'}">{status}</td>
            <td style="color:#f8fafc;">{expected_date if expected_date else 'N/A'}</td>
            <td>{mood_badge}</td>
            <td style="color:#38bdf8; font-weight:500; font-size: 13px;">{schedule_mode}</td>
        </tr>
        """

    html_dashboard = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Oviora Smart Monitor</title>
        <style>
            body {{ font-family: 'Segoe UI', sans-serif; background-color: #0f172a; color: #f8fafc; padding: 20px 40px; margin: 0; }}
            h2 {{ color: #38bdf8; border-bottom: 2px solid #1e293b; padding-bottom: 15px; display: flex; justify-content: space-between; align-items: center;}}
            .panel {{ background: #1e293b; padding: 25px; border-radius: 10px; border: 1px solid #334155; margin-bottom: 30px; }}
            .search-container {{ margin-bottom: 20px; display:flex; justify-content: space-between; align-items: center; }}
            .search-input {{ padding: 12px 20px; width: 400px; border-radius: 8px; border: 1px solid #475569; background: #020617; color: white; }}
            table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; }}
            th, td {{ padding: 16px; text-align: left; border-bottom: 1px solid #334155; }}
            th {{ background-color: #020617; color: #94a3b8; text-transform: uppercase; font-size: 12px; }}
            tr:hover {{ background-color: #334155; }}
            .badge-no {{ color: #64748b; font-size: 12px; font-style: italic; }}
            .badge-yes {{ color: white; padding: 4px 10px; border-radius: 12px; font-size: 11px; font-weight: bold; }}
            .ai-btn {{ background: #8b5cf6; color: white; padding: 12px 24px; border: none; border-radius: 6px; cursor: pointer; font-size: 15px; font-weight:bold; }}
            .ai-btn:hover {{ background: #7c3aed; }}
        </style>
    </head>
    <body>
        <h2><span>🌸 Oviora Smart Live Dashboard</span> <button onclick="location.reload()" style="background:#334155; border:none; color:#fff; padding:8px 16px; border-radius:6px; cursor:pointer;">Refresh</button></h2>
        
        <div class="panel" style="border-left: 4px solid #38bdf8;">
            <h3 style="margin-top: 0; color: #38bdf8;">🧪 Developer Testing Tools</h3>
            <p style="color: #94a3b8; font-size: 14px;">Use this button to test the system anytime. It bypasses the evening-only constraint to let you instantly see what the AI would generate right now.</p>
            <button class="ai-btn" onclick="triggerTest()" id="aiBtn">🧪 Run Instant AI Notification Test</button>
            <span id="aiStatus" style="margin-left:15px; color:#38bdf8; font-weight:bold;"></span>
        </div>

        <div class="search-container">
            <h3 style="margin:0; color:#f8fafc;">All Registered Users</h3>
            <input type="text" id="searchInput" class="search-input" onkeyup="searchTable()" placeholder="🔍 Search users by name or email...">
        </div>

        <table id="userTable">
            <tr>
                <th>User Name</th>
                <th>Email Address</th>
                <th>Current Status</th>
                <th>Expected Period</th>
                <th>Today's Mood</th>
                <th>Smart Notification Frequency</th>
            </tr>
            {rows}
        </table>

        <script>
            function searchTable() {{
                let input = document.getElementById("searchInput");
                let filter = input.value.toUpperCase();
                let table = document.getElementById("userTable");
                let tr = table.getElementsByTagName("tr");
                for (let i = 1; i < tr.length; i++) {{
                    let tdName = tr[i].getElementsByTagName("td")[0];
                    let tdEmail = tr[i].getElementsByTagName("td")[1];
                    if (tdName || tdEmail) {{
                        let txtValue = (tdName.textContent || tdName.innerText) + " " + (tdEmail.textContent || tdEmail.innerText);
                        tr[i].style.display = txtValue.toUpperCase().indexOf(filter) > -1 ? "" : "none";
                    }}
                }}
            }}

            function triggerTest() {{
                const btn = document.getElementById('aiBtn');
                const statusEl = document.getElementById('aiStatus');
                btn.disabled = true; btn.innerText = "⏳ Running Test..."; statusEl.innerText = "";
                fetch('/run_ai_agent', {{ method: 'POST' }})
                .then(res => res.json())
                .then(data => {{
                    btn.disabled = false; btn.innerText = "🧪 Run Instant AI Notification Test";
                    if(data.status === 'success') statusEl.innerText = "✅ Test triggered! Check server terminal logs.";
                }});
            }}
        </script>
    </body>
    </html>
    """
    return html_dashboard

# ==========================================
# ⏰ BACKGROUND AUTOMATION TIME CONFIG
# ==========================================
def start_scheduler():
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    
    scheduler.add_job(func=lambda: run_ai_health_check("09:00 AM Morning Check-in"), trigger="cron", hour=9, minute=0)
    scheduler.add_job(func=lambda: run_ai_health_check("12:00 PM Mid-day Care"), trigger="cron", hour=12, minute=0)
    scheduler.add_job(func=lambda: run_ai_health_check("03:00 PM Afternoon Relief"), trigger="cron", hour=15, minute=0)
    scheduler.add_job(func=lambda: run_ai_health_check("06:00 PM Evening Wrap-up"), trigger="cron", hour=18, minute=0)
    
    scheduler.start()
    log("SCHEDULER CONFIGURED", "Background automation running under dynamic notification constraints.")

def firebase_listener(event):
    try:
        if not event.data or event.path == "/": return
        uid = event.path.strip("/").split("/")[0]
        if not uid: return
        user = db.reference(f"users/{uid}").get()
        if not isinstance(user, dict): return
        user_name = user.get("name")
        user_email = user.get("email")
        if user_name and user_email:
            save_login_local(user_name, user_email, uid)
    except Exception as e: log("LISTENER ERROR", str(e))

def start_listener():
    while True:
        try:
            db.reference("users").listen(firebase_listener)
            while True: time.sleep(3600)
        except Exception as e:
            log("LISTENER CRASHED", str(e))
            time.sleep(5)

if __name__ == "__main__":
    log("OVYORA BACKEND ACTIVE", "Smart Dynamic Notifications & Live Search Enabled")
    start_scheduler()
    Thread(target=start_listener, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=False)
