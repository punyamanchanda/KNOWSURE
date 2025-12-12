import json
import os
from dotenv import load_dotenv
from pathlib import Path
from web3 import Web3

# Load environment variables
load_dotenv("keys.env")

# Connect to Ganache
w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))

if not w3.is_connected():
    raise ConnectionError("❌ Web3 is not connected to Ganache!")

def initVerificationStorage():
    """
    Loads the VerificationStorage smart contract deployed by Truffle.
    """

    # Path to ABI produced by Truffle
    ABI_PATH = Path("../build/contracts/VerificationStorage.json")

    if not ABI_PATH.exists():
        raise FileNotFoundError("❌ VerificationStorage.json ABI file not found!")

    # Load ABI
    with open(ABI_PATH, "r") as file:
        truffle_json = json.load(file)
        abi = truffle_json["abi"]

    # Load deployed contract address from keys.env
    contract_address = os.getenv("VERIFICATION_STORAGE_ADDRESS")
    if not contract_address:
        raise ValueError(
            "❌ VERIFICATION_STORAGE_ADDRESS not found in keys.env. "
            "Add it after migration!"
        )

    # Create contract instance
    contract = w3.eth.contract(address=contract_address, abi=abi)
    print("✔ VerificationStorage loaded at:", contract.address)

    return contract
