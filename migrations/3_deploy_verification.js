// migrations/3_deploy_verification.js
const VerificationStorage = artifacts.require("VerificationStorage");

module.exports = async function (deployer) {
  await deployer.deploy(VerificationStorage);
};
