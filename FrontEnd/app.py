from flask import (
    Flask,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    jsonify,
    session,
)
from kyc import convertDataToJSON, pinJSONtoIPFS, initContract, w3
from datetime import datetime
from zkp import ZKProof
import random
import requests
import json
import os
from pathlib import Path

# Biometric verification (OpenCV-only, ORB)
import cv2
import numpy as np
import base64

# Email (for OTP)
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv


# ---------------------------------------------------------
# ENV + FLASK APP
# ---------------------------------------------------------
load_dotenv()  # load .env / keys.env

app = Flask(__name__)
app.secret_key = "your_secret_key"

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

if not EMAIL_USER or not EMAIL_PASS:
    print("⚠ WARNING: EMAIL_USER or EMAIL_PASS not set. Email OTP will fail.")


# ---------------------------------------------------------
# LOAD SMART CONTRACTS
# ---------------------------------------------------------
# Main KYC contract
kyccontract = initContract()
zkp = ZKProof()

# VerificationStorage contract (on-chain verification flags)
with open(Path("VerificationAbi.json")) as f:
    verification_abi = json.load(f)  # ABI only

verification_address = os.getenv("VERIFICATION_ADDRESS")
if not verification_address:
    raise ValueError("VERIFICATION_ADDRESS not set in env!")

verifycontract = w3.eth.contract(address=verification_address, abi=verification_abi)


# ---------------------------------------------------------
# HELPER: CALCULATE AGE
# ---------------------------------------------------------
def calculate_age(dob):
    birth_date = datetime.strptime(dob, "%d/%m/%Y")
    today = datetime.today()
    return today.year - birth_date.year - (
        (today.month, today.day) < (birth_date.month, birth_date.day)
    )


# ---------------------------------------------------------
# HELPER: SEND EMAIL OTP
# ---------------------------------------------------------
def send_email_otp(recipient, otp):
    if not EMAIL_USER or not EMAIL_PASS:
        print("❌ EMAIL CONFIG MISSING: Cannot send real email.")
        return

    msg = EmailMessage()
    msg["Subject"] = "Knowsure Email Verification OTP"
    msg["From"] = EMAIL_USER
    msg["To"] = recipient
    msg.set_content(f"Your Knowsure Email OTP is {otp}")

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as smtp:
        smtp.login(EMAIL_USER, EMAIL_PASS)
        smtp.send_message(msg)


# ---------------------------------------------------------
# LANDING / CHOOSE USER
# ---------------------------------------------------------
@app.route("/")
def landing():
    return render_template("landing_page.html")


@app.route("/choose_user")
def choose_user():
    return render_template("choose_user.html")


@app.route("/new_user")
def new_user():
    return render_template("kyc_form.html")


# ---------------------------------------------------------
# EXISTING USER LOGIN
# ---------------------------------------------------------
@app.route("/existing-user", methods=["GET", "POST"])
def existing_user():
    if request.method == "GET":
        return render_template("existing_user.html")

    user_id_raw = request.form.get("user_id", "").strip()
    knowsure_id = request.form.get("knowsure_id", "").strip()

    try:
        user_id = w3.to_checksum_address(user_id_raw)
    except Exception:
        return render_template("existing_user.html", error="Invalid Ethereum address!")

    # Direct lookup: KYCRecords[user][knowsureID]
    entry = kyccontract.functions.KYCRecords(user_id, knowsure_id).call()
    stored_knowsure = entry[0]

    if stored_knowsure == "" or stored_knowsure != knowsure_id:
        return render_template("existing_user.html", error="User not found. Try again.")

    report_uri = entry[1]
    zkp_proof = entry[2]

    # Load JSON from IPFS
    url = report_uri.replace("ipfs://", "https://gateway.pinata.cloud/ipfs/")
    raw_json = requests.get(url).json()
    data = raw_json.get("pinataContent", raw_json)

    # Extract fields
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    dob = data.get("date of birth") or data.get("date_of_birth")
    email = data.get("email")
    nationality = data.get("nationality")
    occupation = data.get("occupation")

    # Store in session for UI + flows
    session["first_name"] = first_name
    session["last_name"] = last_name
    session["dob"] = dob
    session["email"] = email
    session["nationality"] = nationality
    session["occupation"] = occupation
    session["knowsure_id"] = knowsure_id
    session["user_id"] = user_id
    session["report_uri"] = report_uri
    session["zkp_proof"] = zkp_proof

    return redirect(url_for("dashboard"))


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))

    user_id = session.get("user_id")
    knowsure_id = session.get("knowsure_id")

    # Read flags ON-CHAIN from VerificationStorage
    try:
        email_verified = verifycontract.functions.emailVerified(user_id, knowsure_id).call()
        mobile_verified = verifycontract.functions.mobileVerified(user_id, knowsure_id).call()
        biometric_verified = verifycontract.functions.biometricVerified(user_id, knowsure_id).call()
    except Exception as e:
        print("⚠ Error reading verification flags:", e)
        email_verified = False
        mobile_verified = False
        biometric_verified = False

    return render_template(
        "dashboard.html",
        first_name=session.get("first_name"),
        last_name=session.get("last_name"),
        dob=session.get("dob"),
        email=session.get("email"),
        nationality=session.get("nationality"),
        occupation=session.get("occupation"),
        knowsure_id=knowsure_id,
        zkp_proof=session.get("zkp_proof"),
        report_uri=session.get("report_uri"),
        user_id=user_id,
        email_verified=email_verified,
        mobile_verified=mobile_verified,
        biometric_verified=biometric_verified,
    )


# ---------------------------------------------------------
# REGISTER NEW USER
# ---------------------------------------------------------
@app.route("/register", methods=["POST"])
def kyc_register():
    try:
        first_name = request.form.get("first_name")
        last_name = request.form.get("last_name")
        dob = request.form.get("dob")
        email = request.form.get("email")
        nationality = request.form.get("nationality")
        occupation = request.form.get("occupation")
        user_id_raw = request.form.get("user_id")

        try:
            user_id = w3.to_checksum_address(user_id_raw)
        except Exception:
            return render_template("kyc_form.html", error_message="Invalid Ethereum Address!")

        age = calculate_age(dob)
        zkp_proof = zkp.generate_proof(age)
        knowsure_id = "KS-" + str(random.randint(100000, 999999))

        json_data = convertDataToJSON(
            first_name, last_name, dob, age, email, nationality, occupation, zkp_proof
        )
        report_uri = pinJSONtoIPFS(json_data)

        tx_hash = kyccontract.functions.registerKYCWithID(
            user_id, knowsure_id, report_uri, zkp_proof
        ).transact({"from": user_id})

        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

        return render_template(
            "kyc_result.html",
            user_id=user_id,
            knowsure_id=knowsure_id,
            report_uri=report_uri,
            zkp_proof=zkp_proof,
            receipt=receipt,
        )

    except Exception as e:
        print("❌ REGISTER ERROR:", e)
        return render_template("kyc_form.html", error_message=str(e))


# ---------------------------------------------------------
# EMAIL VERIFICATION (OTP → ON-CHAIN FLAG)
# ---------------------------------------------------------
@app.route("/verify_email", methods=["GET", "POST"])
def verify_email():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))

    if request.method == "GET":
        # Show page; email already from KYC
        return render_template("verify_email.html", email=session.get("email"))

    # POST → generate OTP & send via Gmail
    email = session.get("email")
    otp = str(random.randint(100000, 999999))
    session["email_otp"] = otp

    print(f"[EMAIL OTP] {otp} sent to {email}")
    try:
        send_email_otp(email, otp)
    except Exception as e:
        print("❌ EMAIL SEND ERROR:", e)
        return render_template(
            "verify_email.html",
            email=email,
            error="Failed to send OTP email. Check email config."
        )

    return render_template("verify_email_otp.html", email=email)


@app.route("/verify_email_otp", methods=["POST"])
def verify_email_otp():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))

    user_otp = request.form.get("otp", "").strip()
    real_otp = session.get("email_otp")

    if real_otp and user_otp == real_otp:
        # Mark email_verified ON-CHAIN
        user_id = session["user_id"]
        knowsure_id = session["knowsure_id"]

        tx = verifycontract.functions.setEmailVerified(user_id, knowsure_id, True).transact(
            {"from": user_id}
        )
        w3.eth.wait_for_transaction_receipt(tx)

        session.pop("email_otp", None)
        return redirect(url_for("dashboard"))

    return render_template(
        "verify_email_otp.html",
        email=session.get("email"),
        error="Incorrect OTP. Try again.",
    )


# ---------------------------------------------------------
# MOBILE VERIFICATION (WhatsApp OTP → ON-CHAIN FLAG)
# ---------------------------------------------------------

# 1) Page where user enters mobile number (JS calls /generate_mobile_otp)
@app.route("/verify_mobile", methods=["GET"])
def verify_mobile():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))
    return render_template("verify_mobile.html")


# 2) Backend endpoint called by JS to generate OTP and return JSON
@app.route("/generate_mobile_otp", methods=["POST"])
def generate_mobile_otp():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    mobile = request.form.get("mobile", "").strip()
    if not mobile:
        return jsonify({"error": "Mobile number is required"}), 400

    otp = str(random.randint(100000, 999999))
    session["mobile_for_otp"] = mobile
    session["mobile_otp"] = otp

    print(f"[MOBILE OTP GENERATED] {otp} for {mobile}")

    # JS will open WhatsApp and redirect to /verify_mobile_otp_page
    return jsonify({"success": True, "otp": otp})


# 3) Page that shows OTP input form
@app.route("/verify_mobile_otp_page")
def verify_mobile_otp_page():
    if "mobile_for_otp" not in session:
        return redirect(url_for("verify_mobile"))

    return render_template("verify_mobile_otp.html", mobile=session.get("mobile_for_otp"))


# 4) POST: user submits OTP → verify → set flag on-chain
@app.route("/verify_mobile_otp", methods=["POST"])
def verify_mobile_otp():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))

    user_otp = request.form.get("otp", "").strip()
    real_otp = session.get("mobile_otp")
    mobile = session.get("mobile_for_otp")

    if real_otp and user_otp == real_otp:
        # Mark mobile_verified ON-CHAIN
        user_id = session["user_id"]
        knowsure_id = session["knowsure_id"]

        tx = verifycontract.functions.setMobileVerified(
            user_id,
            knowsure_id,
            True
        ).transact({"from": user_id})

        w3.eth.wait_for_transaction_receipt(tx)

        session.pop("mobile_otp", None)
        session.pop("mobile_for_otp", None)
        return redirect(url_for("dashboard"))

    return render_template(
        "verify_mobile_otp.html",
        mobile=mobile,
        error="Incorrect OTP. Try again.",
    )


# ---------------------------------------------------------
# BIOMETRIC VERIFICATION (Selfie + ID match → ON-CHAIN FLAG, ORB ONLY)
# ---------------------------------------------------------
@app.route("/biometric_verify")
def biometric_verify():
    if "user_id" not in session:
        return redirect(url_for("existing_user"))
    return render_template("biometric_verify.html")


def decode_base64_image(b64_str):
    """
    Converts base64 dataURL image → OpenCV BGR image
    """
    if "," in b64_str:
        b64_str = b64_str.split(",", 1)[1]
    img_bytes = base64.b64decode(b64_str)
    img_np = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(img_np, cv2.IMREAD_COLOR)
    return img


def orb_similarity(img1, img2):
    """
    Returns similarity score between 0 and 1 using ORB feature matching.
    """
    # Convert to grayscale
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(nfeatures=1000)

    kp1, des1 = orb.detectAndCompute(gray1, None)
    kp2, des2 = orb.detectAndCompute(gray2, None)

    if des1 is None or des2 is None or len(kp1) == 0 or len(kp2) == 0:
        return 0.0  # no features → no match

    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)

    if len(matches) == 0:
        return 0.0

    # Distance: lower is better. We'll count "good" matches.
    distances = [m.distance for m in matches]
    avg_dist = sum(distances) / len(distances)

    # Normalize inverse distance into [0,1]
    # heuristic: distance 0 -> 1.0, distance 100+ -> ~0
    score = max(0.0, min(1.0, (100.0 - avg_dist) / 100.0))
    return score


@app.route("/process_biometrics", methods=["POST"])
def process_biometrics():
    if "user_id" not in session:
        return jsonify({"success": False})

    data = request.json
    selfie = data.get("selfie")
    id_photo = data.get("id_photo")

    if not selfie or not id_photo:
        return jsonify({"success": False})

    img1 = decode_base64_image(selfie)
    img2 = decode_base64_image(id_photo)

    if img1 is None or img2 is None:
        print("❌ Failed to decode one or both images.")
        return jsonify({"success": False})

    try:
        score = orb_similarity(img1, img2)
        print(f"[BIOMETRIC ORB SCORE] {score}")
    except Exception as e:
        print("ORB error:", e)
        return jsonify({"success": False})

    # Threshold: tweakable. Start with 0.35
    if score >= 0.35:
        user_id = session["user_id"]
        knowsure_id = session["knowsure_id"]

        tx = verifycontract.functions.setBiometricVerified(
            user_id, knowsure_id, True
        ).transact({"from": user_id})
        w3.eth.wait_for_transaction_receipt(tx)

        return jsonify({"success": True})

    return jsonify({"success": False})


@app.route("/biometric_success")
def biometric_success():
    return render_template("biometric_success.html")


# ---------------------------------------------------------
# ADMIN + BANK
# ---------------------------------------------------------
@app.route("/admin_login", methods=["POST"])
def admin_login():
    password = request.form.get("password")
    role = request.form.get("role")

    if role == "admin" and password == "admin123":
        return redirect(url_for("admin_page"))
    elif role == "bank" and password == "bank123":
        return redirect(url_for("bank_page"))

    flash("Incorrect password.", "danger")
    return redirect(url_for("landing"))


@app.route("/admin_page")
def admin_page():
    return render_template("admin_page.html")


@app.route("/bank_page")
def bank_page():
    return render_template("bank_page.html")


@app.route("/bank", methods=["POST"])
def bank():
    user_id = request.form.get("user_id")
    result = kyccontract.functions.verifyAge(user_id).call()
    return jsonify({"age_verification": result})


# ---------------------------------------------------------
# RUN APP
# ---------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
