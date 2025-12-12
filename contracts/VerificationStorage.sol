// SPDX-License-Identifier: MIT
pragma solidity ^0.8.17;

contract VerificationStorage {
    // user → knowsureID → status
    mapping(address => mapping(string => bool)) public mobileVerified;
    mapping(address => mapping(string => bool)) public emailVerified;
    mapping(address => mapping(string => bool)) public biometricVerified;

    event MobileVerified(address indexed user, string knowsureID);
    event EmailVerified(address indexed user, string knowsureID);
    event BiometricVerified(address indexed user, string knowsureID);

    function setMobileVerified(
        address user,
        string memory knowsureID,
        bool value
    ) external {
        mobileVerified[user][knowsureID] = value;
        if (value) {
            emit MobileVerified(user, knowsureID);
        }
    }

    function setEmailVerified(
        address user,
        string memory knowsureID,
        bool value
    ) external {
        emailVerified[user][knowsureID] = value;
        if (value) {
            emit EmailVerified(user, knowsureID);
        }
    }

    function setBiometricVerified(
        address user,
        string memory knowsureID,
        bool value
    ) external {
        biometricVerified[user][knowsureID] = value;
        if (value) {
            emit BiometricVerified(user, knowsureID);
        }
    }
}
