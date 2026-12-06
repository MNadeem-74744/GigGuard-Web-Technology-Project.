import os
import re
import time
import uuid
from datetime import timedelta
from functools import wraps

import pymysql
from flask import (Flask, abort, flash, jsonify, redirect, render_template, request, send_from_directory,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import config
from blog_posts import POSTS, get_post
from engine import TOOL_RUNNERS, analyze_offer, offer_intelligence, risk_level

app = Flask(__name__)
app.secret_key = "change-this-secret-key"  # change to any long random text
app.permanent_session_lifetime = timedelta(days=30)   # how long "Remember me" keeps you signed in
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # uploads up to 10 MB

# ---- Evidence vault settings ----
UPLOAD_DIR = os.path.join(app.root_path, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "docx", "txt"}
EVIDENCE_TYPES = ["Contract", "Chat", "Invoice", "Other"]

# ---- Database settings come from config.py ----
DB_CONFIG = {
    "host": config.DB_HOST,
    "user": config.DB_USER,
    "password": config.DB_PASSWORD,
    "database": config.DB_NAME,
    "cursorclass": pymysql.cursors.DictCursor,
}


def get_db():
    return pymysql.connect(**DB_CONFIG)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access only.", "error")
            return redirect(url_for("home"))
        return view(*args, **kwargs)
    return wrapped


def start_session(user, remember=False):
    session.clear()
    session["user_id"] = user["user_id"]
    session["full_name"] = user["full_name"]
    session["role"] = user["role"]
    session.permanent = remember      # True = the browser keeps the login for 30 days


@app.route("/")
def home():
    return render_template("home.html", posts=POSTS[:3])


@app.route("/register", methods=["POST"])
def register():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not full_name or "@" not in email or len(password) < 8:
        flash("Enter your name, a valid email and a password of 8+ characters.", "error")
        return redirect(url_for("login") + "#register")

    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                flash("This email is already registered. Please sign in.", "error")
                return redirect(url_for("login") + "#register")
            cur.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
                (full_name, email, generate_password_hash(password)),
            )
            db.commit()
            cur.execute("SELECT user_id, full_name, role FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for("login") + "#register")

    start_session(user)
    flash("Account created. Welcome to GigGuard!", "success")
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for("login"))

    if not user or not check_password_hash(user["password_hash"], password):
        flash("Wrong email or password.", "error")
        return redirect(url_for("login"))

    start_session(user, remember=bool(request.form.get("remember")))
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/analyze")
@login_required
def analyze():
    return render_template("analyze.html")


def save_assessment(cur, user_id, title, offer_text, payment_terms, risk, ready, indicators, checklist):
    """Store one analysis: the deal, its scores, the warning signs and the checklist.
    Returns (assessment_id, checklist_items) so the page can link to the report and save ticks."""
    cur.execute("INSERT INTO job_offers (user_id, title, offer_text, payment_terms) VALUES (%s, %s, %s, %s)",
                (user_id, title[:150], offer_text, payment_terms))
    offer_id = cur.lastrowid
    cur.execute("INSERT INTO risk_assessments (offer_id, risk_score, readiness_score, risk_level) "
                "VALUES (%s, %s, %s, %s)", (offer_id, risk, ready, risk_level(risk)))
    assessment_id = cur.lastrowid
    cur.executemany("INSERT INTO risk_indicators (assessment_id, rule_id, label, explanation) "
                    "VALUES (%s, %s, %s, %s)",
                    [(assessment_id, i["rule_id"], i["label"], i["explanation"]) for i in indicators])
    items = []
    for text in checklist:
        cur.execute("INSERT INTO checklist_items (assessment_id, item_text) VALUES (%s, %s)", (assessment_id, text))
        items.append({"id": cur.lastrowid, "text": text})
    return assessment_id, items


@app.route("/api/analyze-offer", methods=["POST"])
@login_required
def analyze_offer_api():
    data = request.get_json(silent=True) or {}
    offer_text = (data.get("offer_text") or "").strip()
    payment_terms = (data.get("payment_terms") or "").strip()
    if len(offer_text) < 10:
        return jsonify(error="Paste the job offer text first."), 400

    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT rule_id, rule_name, pattern, weight, explanation "
                        "FROM admin_rules WHERE is_active = 1")
            result = analyze_offer(cur.fetchall(), offer_text, payment_terms)
            assessment_id, items = save_assessment(
                cur, session["user_id"], offer_text[:60], offer_text, payment_terms,
                result["risk"], result["ready"], result["indicators"], result["checklist"])
        db.commit()
        db.close()
    except pymysql.MySQLError as err:
        return jsonify(error=f"Database error: {err}"), 500

    # shape expected by the results panel in app.js
    flags = [[i["label"], i["explanation"], "bad" if i["kind"] == "risk" else "warn",
              "Risk" if i["kind"] == "risk" else "Gap"] for i in result["indicators"]]
    return jsonify(risk=result["risk"], ready=result["ready"], flags=flags, items=items,
                   positives=result["positives"], unknowns=result["unknowns"],
                   intelligence=result["intelligence"], report_url=url_for("report_detail", assessment_id=assessment_id))


# Free quick check for visitors without an account (nothing is saved)
QUICK_LIMIT, QUICK_WINDOW = 20, 3600          # 20 checks per hour per visitor
quick_hits, contact_hits = {}, {}


def rate_limited(store, limit, window):
    """True if this visitor already used up `limit` actions in the last `window` seconds."""
    visitor = request.headers.get("CF-Connecting-IP") or request.remote_addr
    now = time.time()
    hits = [t for t in store.get(visitor, []) if now - t < window]
    limited = len(hits) >= limit
    if not limited:
        hits.append(now)
    store[visitor] = hits
    return limited


def too_many_quick_checks():
    return rate_limited(quick_hits, QUICK_LIMIT, QUICK_WINDOW)


@app.route("/api/quick-check", methods=["POST"])
def quick_check():
    data = request.get_json(silent=True) or {}
    offer_text = (data.get("offer_text") or "").strip()
    if len(offer_text) < 10:
        return jsonify(error="Paste the job offer text first."), 400
    if len(offer_text) > 5000:
        return jsonify(error="That text is too long for a quick check (5000 characters max)."), 400
    if too_many_quick_checks():
        return jsonify(error="You have used the quick check a lot. Please try again later or create an account."), 429
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT rule_id, rule_name, pattern, weight, explanation "
                        "FROM admin_rules WHERE is_active = 1")
            result = analyze_offer(cur.fetchall(), offer_text, "")
        db.close()
    except pymysql.MySQLError as err:
        return jsonify(error=f"Database error: {err}"), 500
    flags = [[i["label"], i["explanation"], "bad" if i["kind"] == "risk" else "warn",
              "Risk" if i["kind"] == "risk" else "Gap"] for i in result["indicators"]]
    return jsonify(risk=result["risk"], flags=flags, positives=result["positives"],
                   unknowns=result["unknowns"], intelligence=result["intelligence"], signup=True)


@app.route("/api/analyze/<tool>", methods=["POST"])
@login_required
def analyze_tool_api(tool):
    """Contract check, scope creep, payment exposure and client check."""
    runner = TOOL_RUNNERS.get(tool)
    if runner is None:
        return jsonify(error="Unknown tool."), 404
    try:
        response, save = runner(request.get_json(silent=True) or {})
    except ValueError as err:
        return jsonify(error=str(err)), 400

    if save:   # contract and client checks produce a risk score, so they are saved like offers
        try:
            db = get_db()
            with db.cursor() as cur:
                assessment_id, items = save_assessment(
                    cur, session["user_id"], save["title"], save["text"], None,
                    save["risk"], save["ready"], save["indicators"], save["checklist"])
            db.commit()
            db.close()
        except pymysql.MySQLError as err:
            return jsonify(error=f"Database error: {err}"), 500
        response["items"] = items
        response["report_url"] = url_for("report_detail", assessment_id=assessment_id)
        response.pop("list", None)
    return jsonify(response)


@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    reports, evidence, recent_files, latest_flags = [], 0, [], []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT ra.assessment_id, jo.title, ra.risk_score, ra.readiness_score, ra.risk_level, "
                        "ra.created_at, "
                        "(SELECT COUNT(*) FROM checklist_items ci WHERE ci.assessment_id = ra.assessment_id "
                        "AND ci.is_done = 1) AS done_items, "
                        "(SELECT COUNT(*) FROM checklist_items ci WHERE ci.assessment_id = ra.assessment_id) AS total_items "
                        "FROM risk_assessments ra JOIN job_offers jo ON jo.offer_id = ra.offer_id "
                        "WHERE jo.user_id = %s ORDER BY ra.created_at DESC LIMIT 50", (uid,))
            reports = cur.fetchall()
            cur.execute("SELECT COUNT(*) AS n FROM evidence_records WHERE user_id = %s", (uid,))
            evidence = cur.fetchone()["n"]
            cur.execute("SELECT file_name, file_type FROM evidence_records WHERE user_id = %s "
                        "ORDER BY uploaded_at DESC LIMIT 3", (uid,))
            recent_files = cur.fetchall()
            if reports:
                cur.execute("SELECT label, rule_id FROM risk_indicators WHERE assessment_id = %s "
                            "ORDER BY indicator_id LIMIT 3", (reports[0]["assessment_id"],))
                latest_flags = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
        reports, evidence = [], 0

    total = len(reports)
    levels = [sum(1 for r in reports if r["risk_level"] == lv) for lv in ("Low", "Medium", "High")]
    items = sum(r["total_items"] for r in reports)
    done = sum(r["done_items"] for r in reports)
    oldest_first = list(reversed(reports))
    stats = {
        "total": total,
        "avg": round(sum(r["risk_score"] for r in reports) / total) if total else 0,
        "high": levels[2],
        "evidence": evidence,
    }
    chart = {
        "labels": [r["created_at"].strftime("%d %b") for r in oldest_first],
        "scores": [r["risk_score"] for r in oldest_first],
        "ready": [r["readiness_score"] for r in oldest_first],
        "levels": levels,
    }
    checklist = {"done": done, "total": items, "pct": round(done / items * 100) if items else 0}
    return render_template("dashboard.html", reports=reports, stats=stats, chart=chart, checklist=checklist,
                           latest=reports[0] if reports else None, latest_flags=latest_flags,
                           recent_files=recent_files, low_pct=round(levels[0] / total * 100) if total else 0)


@app.route("/reports/<int:assessment_id>")
@login_required
def report_detail(assessment_id):
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT ra.assessment_id, ra.risk_score, ra.readiness_score, ra.risk_level, "
                        "ra.created_at, jo.offer_id, jo.title, jo.offer_text, jo.payment_terms "
                        "FROM risk_assessments ra JOIN job_offers jo ON jo.offer_id = ra.offer_id "
                        "WHERE ra.assessment_id = %s AND jo.user_id = %s", (assessment_id, session["user_id"]))
            report = cur.fetchone()
            if not report:
                db.close()
                flash("Report not found.", "error")
                return redirect(url_for("dashboard"))
            cur.execute("SELECT rule_id, label, explanation FROM risk_indicators "
                        "WHERE assessment_id = %s ORDER BY indicator_id", (assessment_id,))
            indicators = cur.fetchall()
            cur.execute("SELECT item_id, item_text, is_done FROM checklist_items "
                        "WHERE assessment_id = %s ORDER BY item_id", (assessment_id,))
            items = cur.fetchall()
            cur.execute("SELECT evidence_id, file_name, file_type FROM evidence_records "
                        "WHERE offer_id = %s AND user_id = %s ORDER BY uploaded_at DESC",
                        (report["offer_id"], session["user_id"]))
            evidence = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for("dashboard"))
    done = sum(1 for i in items if i["is_done"])
    # offer intelligence is recomputed from the saved text (not for contract or client checks)
    intel = None
    if not report["title"].startswith(("Contract check:", "Client check:")):
        intel = offer_intelligence(f"{report['offer_text']} {report['payment_terms'] or ''}")
    return render_template("report.html", r=report, indicators=indicators, items=items,
                           evidence=evidence, done=done, intel=intel)


@app.route("/api/checklist/<int:item_id>", methods=["POST"])
@login_required
def checklist_tick(item_id):
    done = 1 if (request.get_json(silent=True) or {}).get("done") else 0
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT ci.assessment_id FROM checklist_items ci "
                        "JOIN risk_assessments ra ON ra.assessment_id = ci.assessment_id "
                        "JOIN job_offers jo ON jo.offer_id = ra.offer_id "
                        "WHERE ci.item_id = %s AND jo.user_id = %s", (item_id, session["user_id"]))
            row = cur.fetchone()
            if not row:
                db.close()
                return jsonify(error="Item not found."), 404
            cur.execute("UPDATE checklist_items SET is_done = %s WHERE item_id = %s", (done, item_id))
            cur.execute("SELECT COUNT(*) AS total, COALESCE(SUM(is_done), 0) AS done "
                        "FROM checklist_items WHERE assessment_id = %s", (row["assessment_id"],))
            counts = cur.fetchone()
        db.commit()
        db.close()
    except pymysql.MySQLError as err:
        return jsonify(error=f"Database error: {err}"), 500
    return jsonify(done=int(counts["done"]), total=int(counts["total"]))


@app.route("/reports/<int:assessment_id>/checklist/add", methods=["POST"])
@login_required
def checklist_add(assessment_id):
    text = request.form.get("item_text", "").strip()
    if not 3 <= len(text) <= 255:
        flash("Write your own checklist item (3 to 255 characters).", "error")
        return redirect(url_for("report_detail", assessment_id=assessment_id))
    try:
        db = get_db()
        with db.cursor() as cur:
            if not owns_assessment(cur, assessment_id):
                db.close()
                flash("Report not found.", "error")
                return redirect(url_for("dashboard"))
            cur.execute("INSERT INTO checklist_items (assessment_id, item_text) VALUES (%s, %s)",
                        (assessment_id, text))
        db.commit()
        db.close()
        flash("Item added to your checklist.", "success")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return redirect(url_for("report_detail", assessment_id=assessment_id))


@app.route("/reports/<int:assessment_id>/delete", methods=["POST"])
@login_required
def report_delete(assessment_id):
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT jo.offer_id FROM risk_assessments ra "
                        "JOIN job_offers jo ON jo.offer_id = ra.offer_id "
                        "WHERE ra.assessment_id = %s AND jo.user_id = %s", (assessment_id, session["user_id"]))
            row = cur.fetchone()
            if row:   # deleting the deal also removes its scores, warnings and checklist
                cur.execute("DELETE FROM job_offers WHERE offer_id = %s AND user_id = %s",
                            (row["offer_id"], session["user_id"]))
        db.commit()
        db.close()
        flash("Report deleted." if row else "Report not found.", "success" if row else "error")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return redirect(url_for("dashboard"))


# ---------------- Evidence vault ----------------
@app.route("/vault")
@login_required
def vault():
    files, offers = [], []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT e.evidence_id, e.file_name, e.file_type, e.uploaded_at, jo.title "
                        "FROM evidence_records e LEFT JOIN job_offers jo ON jo.offer_id = e.offer_id "
                        "WHERE e.user_id = %s ORDER BY e.uploaded_at DESC", (session["user_id"],))
            files = cur.fetchall()
            cur.execute("SELECT offer_id, title FROM job_offers WHERE user_id = %s "
                        "ORDER BY created_at DESC LIMIT 50", (session["user_id"],))
            offers = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return render_template("vault.html", files=files, offers=offers, types=EVIDENCE_TYPES)


@app.route("/vault/upload", methods=["POST"])
@login_required
def vault_upload():
    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("Choose a file first.", "error")
        return redirect(url_for("vault"))

    ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        flash("Only PDF, PNG, JPG, DOCX and TXT files are allowed.", "error")
        return redirect(url_for("vault"))

    file_type = request.form.get("file_type")
    if file_type not in EVIDENCE_TYPES:
        file_type = "Other"
    original_name = secure_filename(upload.filename) or f"evidence.{ext}"
    stored_name = f"{uuid.uuid4().hex}.{ext}"      # random name on disk, original name in the database
    offer_id = request.form.get("offer_id", type=int)

    try:
        db = get_db()
        with db.cursor() as cur:
            if offer_id:   # the linked deal must belong to this user
                cur.execute("SELECT offer_id FROM job_offers WHERE offer_id = %s AND user_id = %s",
                            (offer_id, session["user_id"]))
                if not cur.fetchone():
                    db.close()
                    flash("That deal was not found.", "error")
                    return redirect(url_for("vault"))
            upload.save(os.path.join(UPLOAD_DIR, stored_name))
            try:
                cur.execute("INSERT INTO evidence_records (user_id, offer_id, file_name, file_path, file_type) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            (session["user_id"], offer_id, original_name, stored_name, file_type))
            except pymysql.MySQLError:
                os.remove(os.path.join(UPLOAD_DIR, stored_name))
                raise
        db.commit()
        db.close()
        flash("Evidence saved.", "success")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return redirect(url_for("vault"))


def find_evidence(evidence_id):
    """Return this user's evidence row, or None (users can only reach their own files)."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute("SELECT evidence_id, file_name, file_path FROM evidence_records "
                    "WHERE evidence_id = %s AND user_id = %s", (evidence_id, session["user_id"]))
        row = cur.fetchone()
    db.close()
    return row


@app.route("/vault/<int:evidence_id>/download")
@login_required
def vault_download(evidence_id):
    try:
        row = find_evidence(evidence_id)
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for("vault"))
    if not row:
        flash("File not found.", "error")
        return redirect(url_for("vault"))
    return send_from_directory(UPLOAD_DIR, row["file_path"], as_attachment=True, download_name=row["file_name"])


@app.route("/vault/<int:evidence_id>/delete", methods=["POST"])
@login_required
def vault_delete(evidence_id):
    try:
        row = find_evidence(evidence_id)
        if not row:
            flash("File not found.", "error")
            return redirect(url_for("vault"))
        db = get_db()
        with db.cursor() as cur:
            cur.execute("DELETE FROM evidence_records WHERE evidence_id = %s AND user_id = %s",
                        (evidence_id, session["user_id"]))
        db.commit()
        db.close()
        try:
            os.remove(os.path.join(UPLOAD_DIR, row["file_path"]))
        except FileNotFoundError:
            pass
        flash("File deleted.", "success")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return redirect(url_for("vault"))


@app.errorhandler(413)
def file_too_large(_):
    flash("That file is too large. The limit is 10 MB.", "error")
    return redirect(url_for("vault"))


# ---------------- Public pages ----------------
@app.route("/features")
def features():
    return render_template("features.html")


@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")


@app.route("/why-gigguard")
def why():
    return render_template("why.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/blog")
def blog():
    return render_template("blog.html", posts=POSTS)


@app.route("/blog/<slug>")
def blog_post(slug):
    post = get_post(slug)
    if post is None:
        abort(404)
    more = [p for p in POSTS if p["slug"] != slug][:3]
    return render_template("blog_post.html", post=post, more=more)


@app.route("/faq")
def faq():
    return render_template("faq.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        if request.form.get("website"):          # hidden field: only bots fill it in
            flash("Thank you! Your message was sent.", "success")
            return redirect(url_for("contact"))
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        if len(name) < 2 or "@" not in email or len(message) < 10:
            flash("Please enter your name, a valid email and a message of 10+ characters.", "error")
        elif len(name) > 100 or len(email) > 150 or len(subject) > 150 or len(message) > 2000:
            flash("One of the fields is too long.", "error")
        elif rate_limited(contact_hits, 5, 3600):
            flash("You have sent several messages already. Please try again later.", "error")
        else:
            admin_write("INSERT INTO contact_messages (full_name, email, subject, message) "
                        "VALUES (%s, %s, %s, %s)", (name, email, subject or None, message),
                        "Thank you! Your message was sent.")
        return redirect(url_for("contact"))
    return render_template("contact.html")


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


# ---------------- Admin: risk rule management ----------------
def read_rule_form(form):
    """Validate the rule form. Returns ((name, pattern, weight, explanation), None) or (None, error)."""
    name = form.get("rule_name", "").strip()
    pattern = form.get("pattern", "").strip()
    explanation = form.get("explanation", "").strip()
    try:
        weight = int(form.get("weight", ""))
    except ValueError:
        weight = 0
    if not name or not pattern:
        return None, "Rule name and pattern are required."
    if not 1 <= weight <= 100:
        return None, "Weight must be a number from 1 to 100."
    try:
        re.compile(pattern)
    except re.error:
        return None, "That pattern is not valid. Use words separated by | (example: gift card|bitcoin)."
    return (name, pattern, weight, explanation), None


def admin_write(sql, params, ok_message):
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute(sql, params)
        db.commit()
        db.close()
        flash(ok_message, "success")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")


# ---------------- Reported patterns ----------------
@app.route("/patterns", methods=["GET", "POST"])
@login_required
def patterns():
    """Users report suspicious offer patterns; the admin reviews them."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        example = request.form.get("example_text", "").strip()
        if len(title) < 5 or len(description) < 10:
            flash("Add a short title (5+ characters) and describe what happened (10+ characters).", "error")
        elif len(title) > 150 or len(description) > 2000 or len(example) > 500:
            flash("One of the fields is too long.", "error")
        else:
            admin_write("INSERT INTO reported_patterns (user_id, title, description, example_text) "
                        "VALUES (%s, %s, %s, %s)",
                        (session["user_id"], title, description, example or None),
                        "Thank you! Your report was sent to the admin.")
        return redirect(url_for("patterns"))

    reports = []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT title, description, status, admin_note, created_at FROM reported_patterns "
                        "WHERE user_id = %s ORDER BY created_at DESC", (session["user_id"],))
            reports = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return render_template("patterns.html", reports=reports)


@app.route("/admin/patterns")
@login_required
@admin_required
def admin_patterns():
    reports = []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT rp.report_id, rp.title, rp.description, rp.example_text, rp.status, "
                        "rp.admin_note, rp.rule_id, rp.created_at, u.full_name "
                        "FROM reported_patterns rp JOIN users u ON u.user_id = rp.user_id "
                        "ORDER BY (rp.status = 'Pending') DESC, rp.created_at DESC LIMIT 100")
            reports = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return render_template("admin_patterns.html", reports=reports)


@app.route("/admin/patterns/<int:report_id>/review", methods=["POST"])
@login_required
@admin_required
def admin_review_pattern(report_id):
    action = request.form.get("action")
    note = request.form.get("admin_note", "").strip()[:255]
    if action not in ("approve", "reject"):
        return redirect(url_for("admin_patterns"))

    rule_data = None   # approving with a pattern also creates a new risk rule
    if action == "approve" and request.form.get("pattern", "").strip():
        rule_data, error = read_rule_form(request.form)
        if error:
            flash(error, "error")
            return redirect(url_for("admin_patterns"))

    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT status FROM reported_patterns WHERE report_id = %s", (report_id,))
            row = cur.fetchone()
            if not row or row["status"] != "Pending":
                db.close()
                flash("This report was already reviewed.", "error")
                return redirect(url_for("admin_patterns"))
            rule_id = None
            if rule_data:
                cur.execute("INSERT INTO admin_rules (rule_name, pattern, weight, explanation) "
                            "VALUES (%s, %s, %s, %s)", rule_data)
                rule_id = cur.lastrowid
            cur.execute("UPDATE reported_patterns SET status = %s, admin_note = %s, rule_id = %s, "
                        "reviewed_at = NOW() WHERE report_id = %s",
                        ("Approved" if action == "approve" else "Rejected", note or None, rule_id, report_id))
        db.commit()
        db.close()
        flash("Report approved and a new risk rule was added." if rule_data
              else "Report approved." if action == "approve" else "Report rejected.", "success")
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return redirect(url_for("admin_patterns"))


@app.route("/admin")
@login_required
@admin_required
def admin():
    rules = []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT rule_id, rule_name, pattern, weight, explanation, is_active "
                        "FROM admin_rules ORDER BY rule_id")
            rules = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return render_template("admin.html", rules=rules)


@app.route("/admin/rules/add", methods=["POST"])
@login_required
@admin_required
def admin_add_rule():
    data, error = read_rule_form(request.form)
    if error:
        flash(error, "error")
    else:
        admin_write("INSERT INTO admin_rules (rule_name, pattern, weight, explanation) "
                    "VALUES (%s, %s, %s, %s)", data, "Rule added.")
    return redirect(url_for("admin"))


@app.route("/admin/rules/<int:rule_id>/update", methods=["POST"])
@login_required
@admin_required
def admin_update_rule(rule_id):
    data, error = read_rule_form(request.form)
    if error:
        flash(error, "error")
    else:
        is_active = 1 if request.form.get("is_active") else 0
        admin_write("UPDATE admin_rules SET rule_name=%s, pattern=%s, weight=%s, explanation=%s, is_active=%s "
                    "WHERE rule_id=%s", (*data, is_active, rule_id), "Rule saved.")
    return redirect(url_for("admin"))


@app.route("/admin/rules/<int:rule_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_delete_rule(rule_id):
    admin_write("DELETE FROM admin_rules WHERE rule_id=%s", (rule_id,), "Rule deleted.")
    return redirect(url_for("admin"))


@app.route("/admin/messages")
@login_required
@admin_required
def admin_messages():
    messages = []
    try:
        db = get_db()
        with db.cursor() as cur:
            cur.execute("SELECT message_id, full_name, email, subject, message, is_read, created_at "
                        "FROM contact_messages ORDER BY is_read, created_at DESC LIMIT 100")
            messages = cur.fetchall()
        db.close()
    except pymysql.MySQLError as err:
        flash(f"Database error: {err}", "error")
    return render_template("admin_messages.html", messages=messages)


@app.route("/admin/messages/<int:message_id>/read", methods=["POST"])
@login_required
@admin_required
def admin_message_read(message_id):
    admin_write("UPDATE contact_messages SET is_read = 1 WHERE message_id = %s", (message_id,), "Marked as read.")
    return redirect(url_for("admin_messages"))


@app.route("/admin/messages/<int:message_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_message_delete(message_id):
    admin_write("DELETE FROM contact_messages WHERE message_id = %s", (message_id,), "Message deleted.")
    return redirect(url_for("admin_messages"))


if __name__ == "__main__":
    app.run(debug=True)
