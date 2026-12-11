import os
import socket
import sqlite3
import smtplib
import urllib.parse
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "zeeyaah-pisonet-lapulapu-secret-2026")

# ============================================================
# CONFIGURATION — EDIT SHOP DETAILS, PIN, PRICES & ALERTS HERE
# ============================================================
CONFIG = {
    "SHOP_NAME": "Zeeyaah Pisonet and Computer Parts",
    "SHOP_ADDRESS": "Timpolok Road, Timpolok Babag, Lapu-Lapu City, Cebu",
    "SHOP_PHONE": "0946 299 4316",
    "SHOP_HOURS": "Monday – Saturday, 9:00 AM – 6:00 PM",
    "ADMIN_PIN": os.environ.get("ADMIN_PIN", "1234"),  # Change this before sharing publicly!
    "PORT": int(os.environ.get("PORT", 5000)),

    # Optional Email Alerts (Requires Gmail App Password)
    "SMTP_ENABLED": False,
    "SMTP_EMAIL": "YOUR_EMAIL@gmail.com",
    "SMTP_APP_PASSWORD": "xxxx xxxx xxxx xxxx",

    # Optional PH SMS Alerts via Semaphore.co
    "SEMAPHORE_API_KEY": os.environ.get("SEMAPHORE_API_KEY", ""),
    "SHOP_SMS_NUMBER": "09462994316",

    "PRICE_LIST": [
        ("Diagnostic / Check-up Fee", "₱150 (Waived if repair proceeds)"),
        ("OS Reformat + Drivers + Office + Game Menu Setup", "₱350 – ₱500 / unit"),
        ("Deep Cleaning + Thermal Paste Repasting", "₱250 – ₱350 / unit"),
        ("Coin Slot / Timer Board Calibration & Wiring Repair", "₱200 – ₱450"),
        ("Hardware Upgrade / Part Installation (Labor)", "₱200 – ₱400"),
        ("Network / LAN Cabling / Piso WiFi Troubleshooting", "₱300 – ₱600"),
        ("Home Service Fee (Lapu-Lapu City Area)", "+₱150 – ₱250 (varies by barangay)"),
    ]
}

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zeeyaah_bookings.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                mobile TEXT NOT NULL,
                email TEXT,
                service_type TEXT NOT NULL,
                address TEXT,
                device_types TEXT NOT NULL,
                unit_count TEXT NOT NULL,
                issues TEXT NOT NULL,
                problem_desc TEXT NOT NULL,
                appt_date TEXT NOT NULL,
                appt_time TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL
            )
        """)


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def send_notifications(booking):
    summary = (
        f"Name: {booking['full_name']}\n"
        f"Mobile: {booking['mobile']}\n"
        f"Email: {booking['email'] or 'N/A'}\n"
        f"Service: {booking['service_type']}\n"
        f"Address: {booking['address'] or 'Walk-in'}\n"
        f"Devices: {booking['device_types']} ({booking['unit_count']} unit/s)\n"
        f"Issues: {booking['issues']}\n"
        f"Details: {booking['problem_desc']}\n"
        f"Schedule: {booking['appt_date']} | {booking['appt_time']}"
    )

    # 1. Email Notification
    if CONFIG["SMTP_ENABLED"] and CONFIG["SMTP_EMAIL"] != "YOUR_EMAIL@gmail.com":
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(CONFIG["SMTP_EMAIL"], CONFIG["SMTP_APP_PASSWORD"])

                shop_msg = EmailMessage()
                shop_msg["Subject"] = f"[New Repair Booking] {booking['full_name']} - {booking['appt_date']}"
                shop_msg["From"] = CONFIG["SMTP_EMAIL"]
                shop_msg["To"] = CONFIG["SMTP_EMAIL"]
                shop_msg.set_content(f"New Repair Appointment for {CONFIG['SHOP_NAME']}\n\n{summary}")
                server.send_message(shop_msg)

                if booking["email"] and "@" in booking["email"]:
                    cust_msg = EmailMessage()
                    cust_msg["Subject"] = f"Booking Received - {CONFIG['SHOP_NAME']}"
                    cust_msg["From"] = CONFIG["SMTP_EMAIL"]
                    cust_msg["To"] = booking["email"]
                    cust_msg.set_content(
                        f"Hi {booking['full_name']},\n\n"
                        f"Thank you for booking with {CONFIG['SHOP_NAME']}! We will contact {booking['mobile']} shortly.\n\n"
                        f"{summary}\n\nLocation: {CONFIG['SHOP_ADDRESS']}\nContact: {CONFIG['SHOP_PHONE']}"
                    )
                    server.send_message(cust_msg)
        except Exception as e:
            print(f"[Email Alert Warning] {e}")

    # 2. Semaphore SMS Notification
    if CONFIG["SEMAPHORE_API_KEY"] and CONFIG["SHOP_SMS_NUMBER"]:
        try:
            sms_text = (
                f"ZEEYAAH REPAIR: {booking['full_name']} ({booking['mobile']}) - "
                f"{booking['service_type']} on {booking['appt_date']} ({booking['appt_time']})."
            )
            data = urllib.parse.urlencode({
                "apikey": CONFIG["SEMAPHORE_API_KEY"],
                "number": CONFIG["SHOP_SMS_NUMBER"],
                "message": sms_text
            }).encode("utf-8")
            req = urllib.request.Request("https://api.semaphore.co/api/v4/messages", data=data)
            urllib.request.urlopen(req, timeout=8)
        except Exception as e:
            print(f"[SMS Alert Warning] {e}")


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


BASE_CSS = """
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', Arial, sans-serif; }
  body { background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px; }
  .container { max-width: 820px; margin: auto; }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 24px; margin-bottom: 20px; }
  h1, h2, h3 { margin-top: 0; color: #38bdf8; }
  .meta { color: #94a3b8; font-size: 0.95rem; line-height: 1.6; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; }
  th, td { text-align: left; padding: 10px; border-bottom: 1px solid #334155; font-size: 0.92rem; }
  th { color: #38bdf8; }
  label { display: block; font-weight: 600; margin: 14px 0 6px; color: #f8fafc; }
  input[type=text], input[type=email], input[type=date], input[type=password], select, textarea {
    width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid #475569;
    background: #0f172a; color: #f8fafc; font-size: 0.95rem;
  }
  .check-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 8px; margin-top: 6px; }
  .check-item { background: #0f172a; padding: 8px 12px; border-radius: 8px; border: 1px solid #334155; display: flex; align-items: center; gap: 8px; font-weight: normal; margin: 0; cursor: pointer; }
  .btn { background: #0284c7; color: #fff; border: none; padding: 12px 20px; border-radius: 8px; font-size: 1rem; font-weight: 600; cursor: pointer; margin-top: 18px; }
  .btn:hover { background: #0369a1; }
  .btn-sm { padding: 6px 10px; font-size: 0.82rem; margin-top: 0; }
  .btn-danger { background: #dc2626; }
  .badge { padding: 4px 8px; border-radius: 6px; font-size: 0.8rem; font-weight: 600; }
  .Pending { background: #854d0e; color: #fef08a; }
  .Confirmed { background: #1e40af; color: #bfdbfe; }
  .Completed { background: #166534; color: #bbf7d0; }
  .nav { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
  a { color: #38bdf8; text-decoration: none; }
</style>
"""

BOOKING_HTML = """
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ config.SHOP_NAME }} — Online Repair Appointment</title>{{ css|safe }}</head>
<body>
<div class="container">
  <div class="nav">
    <strong>{{ config.SHOP_NAME }}</strong>
    <a href="/admin">Admin Dashboard →</a>
  </div>

  <div class="card">
    <h1>Online Repair Appointment</h1>
    <div class="meta">
      📍 <strong>Location:</strong> {{ config.SHOP_ADDRESS }}<br>
      📞 <strong>Contact:</strong> {{ config.SHOP_PHONE }}<br>
      🕒 <strong>Repair Hours:</strong> {{ config.SHOP_HOURS }}
    </div>
  </div>

  {% if submitted %}
  <div class="card" style="border-color:#22c55e;">
    <h2 style="color:#4ade80;">✓ Appointment Request Submitted!</h2>
    <p>Thank you, <strong>{{ booking.full_name }}</strong>. Your booking reference is <strong>#{{ booking_id }}</strong>.</p>
    <p>We will text or call <strong>{{ booking.mobile }}</strong> shortly to confirm your schedule on <strong>{{ booking.appt_date }} ({{ booking.appt_time }})</strong>.</p>
    <a href="/"><button class="btn">Book Another Unit</button></a>
  </div>
  {% else %}

  <div class="card">
    <h2>Service Price List (Estimated Starting Rates)</h2>
    <table>
      <tr><th>Service</th><th>Estimated Rate</th></tr>
      {% for service, rate in config.PRICE_LIST %}
      <tr><td>{{ service }}</td><td><strong>{{ rate }}</strong></td></tr>
      {% endfor %}
    </table>
    <p class="meta" style="margin-top:10px;">Note: Final quote depends on inspection and replacement parts needed.</p>
  </div>

  <form method="POST" class="card">
    <h2>Customer & Appointment Details</h2>

    <label>Full Name *</label>
    <input type="text" name="full_name" required placeholder="Juan Dela Cruz">

    <label>Mobile Number (Call / Text / Messenger) *</label>
    <input type="text" name="mobile" required placeholder="09XX XXX XXXX">

    <label>Email Address (Optional — for booking receipt)</label>
    <input type="email" name="email" placeholder="customer@email.com">

    <label>Service Type *</label>
    <select name="service_type" required>
      <option value="Walk-in Repair">Walk-in Repair (Timpolok Road, Timpolok Babag, Lapu-Lapu City)</option>
      <option value="Home Service Repair">Home Service Repair (Lapu-Lapu City Area)</option>
    </select>

    <label>Complete Address / Landmark (Required for Home Service)</label>
    <textarea name="address" rows="2" placeholder="Barangay, Street, Nearest Landmark"></textarea>

    <label>Unit / Device Type *</label>
    <div class="check-grid">
      {% for dev in ['Pisonet Box / Arcade Unit', 'Desktop PC / Gaming System Unit', 'Coin Slot / Timer Board / Wiring', 'Laptop', 'Monitor / Peripherals', 'Other'] %}
      <label class="check-item"><input type="checkbox" name="device_types" value="{{ dev }}"> {{ dev }}</label>
      {% endfor %}
    </div>

    <label>Number of Units for Repair *</label>
    <input type="text" name="unit_count" required value="1">

    <label>Issue / Service Needed *</label>
    <div class="check-grid">
      {% for iss in ["No Power / Won't Boot / Blue Screen", 'Coin Slot / Timer Calibration or Replacement', 'OS Reformat / Windows & Game Launcher Setup', 'Hardware Upgrade / Part Replacement', 'Cleaning / Thermal Paste Repasting', 'Network / LAN / Piso WiFi Troubleshooting', 'Other'] %}
      <label class="check-item"><input type="checkbox" name="issues" value="{{ iss }}"> {{ iss }}</label>
      {% endfor %}
    </div>

    <label>Describe the Problem *</label>
    <textarea name="problem_desc" rows="3" required placeholder="Describe symptoms, error messages, or specific parts needed..."></textarea>

    <label>Preferred Appointment Date *</label>
    <input type="date" name="appt_date" required>

    <label>Preferred Time Window (Mon–Sat, 9:00 AM – 6:00 PM) *</label>
    <select name="appt_time" required>
      <option value="Morning (9:00 AM – 12:00 PM)">Morning (9:00 AM – 12:00 PM)</option>
      <option value="Early Afternoon (1:00 PM – 3:30 PM)">Early Afternoon (1:00 PM – 3:30 PM)</option>
      <option value="Late Afternoon (3:30 PM – 6:00 PM)">Late Afternoon (3:30 PM – 6:00 PM)</option>
    </select>

    <label class="check-item" style="margin-top:16px;">
      <input type="checkbox" required> I understand the estimated service rates listed above.
    </label>

    <button type="submit" class="btn">Submit Repair Appointment</button>
  </form>
  {% endif %}
</div>
</body>
</html>
"""

ADMIN_HTML = """
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Admin — {{ config.SHOP_NAME }}</title>{{ css|safe }}</head>
<body>
<div class="container" style="max-width:1100px;">
  <div class="nav">
    <a href="/">← Back to Booking Form</a>
    <a href="/admin/logout">Logout</a>
  </div>
  <div class="card">
    <h2>Repair Bookings Dashboard ({{ bookings|length }} total)</h2>
    <div style="overflow-x:auto;">
      <table>
        <tr>
          <th>#</th><th>Customer</th><th>Service & Address</th><th>Units & Issue</th><th>Schedule</th><th>Status</th><th>Action</th>
        </tr>
        {% for b in bookings %}
        <tr>
          <td>{{ b.id }}</td>
          <td><strong>{{ b.full_name }}</strong><br>{{ b.mobile }}<br><span class="meta">{{ b.email }}</span></td>
          <td><strong>{{ b.service_type }}</strong><br><span class="meta">{{ b.address or 'Walk-in' }}</span></td>
          <td><strong>{{ b.unit_count }}x</strong> {{ b.device_types }}<br><em>{{ b.issues }}</em><br><span class="meta">{{ b.problem_desc }}</span></td>
          <td>{{ b.appt_date }}<br>{{ b.appt_time }}</td>
          <td><span class="badge {{ b.status }}">{{ b.status }}</span></td>
          <td>
            <form method="POST" action="/admin/status/{{ b.id }}" style="display:flex;gap:4px;flex-wrap:wrap;">
              <select name="status" style="padding:4px;font-size:0.82rem;width:auto;">
                <option value="Pending" {% if b.status=='Pending' %}selected{% endif %}>Pending</option>
                <option value="Confirmed" {% if b.status=='Confirmed' %}selected{% endif %}>Confirmed</option>
                <option value="Completed" {% if b.status=='Completed' %}selected{% endif %}>Completed</option>
              </select>
              <button class="btn btn-sm" type="submit">Save</button>
            </form>
            <form method="POST" action="/admin/delete/{{ b.id }}" style="margin-top:4px;" onsubmit="return confirm('Delete booking #{{ b.id }}?');">
              <button class="btn btn-sm btn-danger" type="submit">Delete</button>
            </form>
          </td>
        </tr>
        {% endfor %}
      </table>
    </div>
  </div>
</div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        devices = ", ".join(request.form.getlist("device_types")) or "Unspecified"
        issues = ", ".join(request.form.getlist("issues")) or "General Repair"
        booking = {
            "full_name": request.form.get("full_name", "").strip(),
            "mobile": request.form.get("mobile", "").strip(),
            "email": request.form.get("email", "").strip(),
            "service_type": request.form.get("service_type", ""),
            "address": request.form.get("address", "").strip(),
            "device_types": devices,
            "unit_count": request.form.get("unit_count", "1").strip(),
            "issues": issues,
            "problem_desc": request.form.get("problem_desc", "").strip(),
            "appt_date": request.form.get("appt_date", ""),
            "appt_time": request.form.get("appt_time", ""),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        with get_db() as conn:
            cur = conn.execute("""
                INSERT INTO bookings (full_name, mobile, email, service_type, address, device_types,
                                      unit_count, issues, problem_desc, appt_date, appt_time, created_at)
                VALUES (:full_name, :mobile, :email, :service_type, :address, :device_types,
                        :unit_count, :issues, :problem_desc, :appt_date, :appt_time, :created_at)
            """, booking)
            booking_id = cur.lastrowid

        send_notifications(booking)
        return render_template_string(BOOKING_HTML, config=CONFIG, css=BASE_CSS, submitted=True, booking=booking, booking_id=booking_id)

    return render_template_string(BOOKING_HTML, config=CONFIG, css=BASE_CSS, submitted=False)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = ""
    if request.method == "POST":
        if request.form.get("pin") == CONFIG["ADMIN_PIN"]:
            session["is_admin"] = True
            return redirect(url_for("admin_dashboard"))
        error = "Incorrect Admin PIN."
    return render_template_string(f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Admin Login</title>{BASE_CSS}</head>
        <body><div class="container" style="max-width:400px;margin-top:60px;">
        <form method="POST" class="card"><h2>Admin Login</h2>
        <p style="color:#f87171;">{error}</p>
        <label>Enter Admin PIN</label><input type="password" name="pin" required autofocus>
        <button class="btn" type="submit">Unlock Dashboard</button></form></div></body></html>
    """)


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    with get_db() as conn:
        bookings = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
    return render_template_string(ADMIN_HTML, config=CONFIG, css=BASE_CSS, bookings=bookings)


@app.route("/admin/status/<int:booking_id>", methods=["POST"])
@admin_required
def update_status(booking_id):
    new_status = request.form.get("status", "Pending")
    with get_db() as conn:
        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (new_status, booking_id))
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/delete/<int:booking_id>", methods=["POST"])
@admin_required
def delete_booking(booking_id):
    with get_db() as conn:
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    return redirect(url_for("admin_dashboard"))


init_db()

if __name__ == "__main__":
    lan_ip = get_lan_ip()
    port = CONFIG["PORT"]
    print("=" * 60)
    print(f"  {CONFIG['SHOP_NAME']} - Appointment Server")
    print(f"  Local URL : http://localhost:{port}")
    print(f"  Shop LAN  : http://{lan_ip}:{port}")
    print(f"  Admin URL : http://localhost:{port}/admin  (PIN: {CONFIG['ADMIN_PIN']})")
    print("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=False)
