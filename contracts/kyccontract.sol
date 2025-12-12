// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract KYCVerification {

    // ================================
    // KYC ENTRY (per knowsure ID)
    // ================================
    struct KYCEntry {
        string knowsureID;
        string report_uri;
        string zkp_proof;
        uint end_date;
    }

    // Mapping: user → knowsureID → KYCEntry
    mapping(address => mapping(string => KYCEntry)) public KYCRecords;

    // Mapping: user → list of knowsureIDs
    mapping(address => string[]) public userKnowsureIDs;


    // ================================
    // REGISTER NEW KYC WITH KNOWSURE ID
    // ================================
    function registerKYCWithID(
        address userID,
        string memory knowsureID,
        string memory report_uri,
        string memory zkp_proof
    ) public {

        require(
            bytes(KYCRecords[userID][knowsureID].knowsureID).length == 0,
            " Knowsure ID already exists"
        );

        KYCRecords[userID][knowsureID] = KYCEntry({
            knowsureID: knowsureID,
            report_uri: report_uri,
            zkp_proof: zkp_proof,
            end_date: block.timestamp + 365 days
        });

        userKnowsureIDs[userID].push(knowsureID);
    }


    // ================================
    // VERIFY USER + KNOWSURE ID
    // ================================
    function verifyExistingUser(
        address userID,
        string memory knowsureID
    ) public view returns (bool) {

        return bytes(KYCRecords[userID][knowsureID].knowsureID).length != 0;
    }


    // ================================
    // GET TOTAL KNOWSURE IDS FOR USER
    // ================================
    function getKnowsureCount(address user) public view returns(uint) {
        return userKnowsureIDs[user].length;
    }
}
