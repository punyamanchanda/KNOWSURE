import requests
import json
import os
from pathlib import Path
from dotenv import load_dotenv

from web3 import Web3

# Load .env file
load_dotenv("keys.env")

# -----------------------------
# Pinata API Headers
# -----------------------------
PINATA_API_KEY = os.getenv("PINATA_API_KEY")
PINATA_SECRET = os.getenv("PINATA_SECRET_API_KEY")

headers = {
    "Content-Type": "application/json",
    "pinata_api_key": PINATA_API_KEY,
    "pinata_secret_api_key": PINATA_SECRET,
}

# -----------------------------
# Web3 Setup
# -----------------------------
w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))


# -------------------------------------------------
# Load KYCVerification Contract
# -------------------------------------------------
def initContract():
    ABI_PATH = Path("../build/contracts/KYCVerification.json")

    if not ABI_PATH.exists():
        raise FileNotFoundError("ABI file not found at ../build/contracts/KYCVerification.json")

    with open(ABI_PATH) as f:
        truffle_json = json.load(f)
        abi = truffle_json["abi"]

    contract_address = os.getenv("KYC_ADDRESS")
    if not contract_address:
        raise ValueError("❌ ERROR: KYC_ADDRESS missing in keys.env")

    contract = w3.eth.contract(address=contract_address, abi=abi)
    print("KYC Contract loaded at:", contract.address)
    return contract


# -------------------------------------------------
# Convert KYC Data → JSON Upload Format
# -------------------------------------------------
def convertDataToJSON(first_name, last_name, dob, age, email, nationality, occupation, zkp_proof):

    json_body = {
        "pinataOptions": {"cidVersion": 1},
        "pinataContent": {
            "title": "Knowsure KYC Report",
            "first_name": first_name,
            "last_name": last_name,
            "date of birth": dob,
            "age": age,
            "email": email,
            "nationality": nationality,
            "occupation": occupation,
            "zkp_proof": zkp_proof,
        },
    }

    return json.dumps(json_body)


# -------------------------------------------------
# Upload JSON to IPFS via Pinata
# -------------------------------------------------
def pinJSONtoIPFS(json_data):

    res = requests.post(
        "https://api.pinata.cloud/pinning/pinJSONToIPFS",
        data=json_data,
        headers=headers,
    )

    if res.status_code != 200:
        print("❌ Pinata Error Response:", res.text)
        raise Exception("Pinata upload failed.")

    output = res.json()

    if "IpfsHash" not in output:
        print("❌ Pinata returned invalid JSON:", output)
        raise KeyError("Pinata did not return IpfsHash!")

    ipfs_hash = output["IpfsHash"]
    print("✅ IPFS Upload Successful →", ipfs_hash)

    return f"ipfs://{ipfs_hash}"


