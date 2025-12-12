KnowSure – Decentralized KYC Verification System

A Blockchain + ZKP + IPFS Powered Identity Verification Platform
KnowSure is a decentralized KYC (Know Your Customer) platform built using:

Ethereum Smart Contracts
Zero-Knowledge Proofs (ZKPs) for age verification
IPFS (Pinata) for tamper-proof document storage
Gmail SMTP-based Email OTP verification
WhatsApp OTP simulation
OpenCV-based Biometric (Face Match) verification
Flask Web Application Frontend

It provides a secure, privacy-preserving, web-based KYC system suitable for fintech, banks, identity verification portals, and Web3 applications.

🌟 Features

🧾 1. User Registration & Identity Storage

Users submit KYC details (Name, DOB, Email, Nationality, Occupation).
Age is calculated and verified using Zero-Knowledge Proof.
Data is uploaded as encrypted JSON to IPFS (Pinata).
IPFS hash and ZKP proof stored on-chain in the KYC Smart Contract.

🔑 2. Existing User Login

Users log in using:
Ethereum Wallet Address
KnowSure ID (auto-generated)
System retrieves user data from IPFS using multi-gateway fallback to prevent gateway failures.

📧 3. Email Verification (OTP)

Email OTP sent using Gmail SMTP + App Passwords.
OTP submission triggers:
setEmailVerified() on Verification Smart Contract.

📱 4. Mobile Verification (WhatsApp OTP Simulation)

OTP generated on backend
WhatsApp deep-link auto-opens with a message
User enters OTP → Verification stored on-chain

🧍‍♂️ 5. Biometric (Face Match) Verification

User captures:
Selfie
ID photo
OpenCV performs face detection & comparison
If similarity score passes threshold → biometric flag set on-chain

💼 6. Admin & Bank Dashboards

Admin Login
Bank Login
Bank can verify:
verifyAge() using ZKP proof

🔐 7. On-Chain Verification Flags

The contract stores verification states such as:
emailVerified
mobileVerified
biometricVerified
These flags appear in the UI dashboard.

🏗️ Project Architecture
Frontend (Flask)
│
├── Email OTP Verification (SMTP)
├── Mobile OTP (WhatsApp)
├── Biometric Verification (OpenCV)
│
Smart Contracts (Solidity)
│   ├── KYC Contract (Stores records + IPFS hash)
│   └── VerificationStorage Contract
│
Off-Chain Storage: IPFS via Pinata
ZKP Engine: Python-based Proof Generator
Backend: Python + Flask

📦 Tech Stack
Backend
Python 3
Flask
Web3.py
Zero-Knowledge Proof Module
OpenCV (cv2)
NumPy
Requests
smtplib + SSL
Frontend
HTML / CSS / Bootstrap
JavaScript (for webcam + OTP flows)
Blockchain
Solidity
Hardhat / Ganache
Ethereum Local Network
Storage
IPFS (Pinata)

Multi-gateway fallback system

⚙️ Installation & Setup
1. Clone Repo
git clone https://github.com/<your-username>/KnowSure.git
cd KnowSure

2. Install Dependencies
pip install -r requirements.txt

3. Create .env file
EMAIL_USER=yourgmail@gmail.com
EMAIL_PASS=your_app_password
VERIFICATION_ADDRESS=0xYourContractAddress


⚠️ Gmail requires an App Password, not your normal password.

4. Start Flask App
python app.py

🧪 Testing the System
1️⃣ Register New User

→ Submit KYC form
→ ZKP generated
→ Data uploaded to IPFS
→ Transaction stored on Ethereum

2️⃣ Login as Existing User

→ Enter address + KnowSure ID
→ App loads IPFS data using multiple fallback gateways

3️⃣ Email OTP

→ OTP delivered via Gmail
→ Submit → Verified on-chain

4️⃣ Mobile OTP

→ OTP generated backend
→ WhatsApp opens
→ Submit OTP → Verified on-chain

5️⃣ Biometric Verification

→ Take selfie + ID photo
→ OpenCV compares embeddings
→ Verified on-chain

6️⃣ Bank Dashboard

→ Enter user ID
→ Check age validity (ZKP)
