import json
from pathlib import Path

with open(Path("D:\sem-7\MAJOR1\KnowSure\build\contracts\KYC.json")) as f:
    contract_json = json.load(f)

abi = contract_json["abi"]  # This is what Web3.py needs
contract_address = "0x3820C9c0D125C3FFDCDd5e317a907B30c530FFA4"  # Use the deployed address from Ganache or contract_json["networks"]


