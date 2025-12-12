console.log("A: Script started");

import Web3 from "web3";
import fs from "fs";

console.log("B: Web3 imported");
console.log("C: FS imported");

// Create Web3 instance (correct way)
const web3 = new Web3("http://127.0.0.1:7545");
console.log("D: Web3 instance created");

// Load ABI
console.log("E: Reading ABI file");
const contractJson = JSON.parse(fs.readFileSync("./build/contracts/KYCVerification.json", "utf8"));
console.log("F: ABI loaded");

const abi = contractJson.abi;
console.log("G: ABI extracted");

// Contract address
const contractAddress = "0x2A6Da8d06108254F75ab03D7bBcbDEe029dFff4B";
console.log("H: Contract address set:", contractAddress);

// Create contract instance
let contract;
try {
    contract = new web3.eth.Contract(abi, contractAddress);
    console.log("I: Contract instance created");
} catch (err) {
    console.error("❌ Contract creation error:", err);
}
// -------------------------------------------------------
// MAIN FUNCTION
// -------------------------------------------------------
async function viewKYC() {
    console.log("J: Entered viewKYC");

    try {
        const accounts = await web3.eth.getAccounts();
        console.log("K: Accounts =", accounts);

        const user = accounts[7];
        console.log("L: Using user =", user);

        console.log("M: Calling getKnowsureCount");
        const count = await contract.methods.getKnowsureCount(user).call();
        console.log("N: Count =", count);

        if (count == 0) {
            console.log("⛔ No KYC found for user");
            return;
        }

        let ids = [];
        for (let i = 0; i < count; i++) {
            let id = await contract.methods.userKnowsureIDs(user, i).call();
            ids.push(id);
        }

        console.log("O: KnowSure IDs =", ids);

        for (let id of ids) {
            const entry = await contract.methods.KYCRecords(user, id).call();
            console.log("P: KYC entry =", entry);
        }
    }
    catch (err) {
        console.error("❌ ERROR:", err);
    }
}

console.log("Q: Calling viewKYC");

// Actually RUN the function!
viewKYC()
    .then(() => console.log("R: viewKYC finished"))
    .catch(err => console.error("❌ viewKYC crashed:", err));

console.log("S: End of script loaded");
