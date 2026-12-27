// Cloudflare Web Analytics. The beacon measures page views, referrers and page
// speed without cookies or storage. The version is pinned by the path of the
// script and by its integrity hash, so a new version needs a new pair.
// scripts/ci/site/check_csp.py holds its own copy of these values on purpose:
// a change is made in both places.

export const beaconEndpoint = "https://cloudflareinsights.com";
export const beaconUrl =
	"https://static.cloudflareinsights.com/beacon.min.js/vce701823e78c4301a35b7e07294d87301792088814092";
// The digest is the sha512 of the bytes the pinned path serves, in base64.
// To change the version, hash the new file with `openssl dgst -sha512 -binary <file> | openssl base64 -A`
// and load the page: the browser console refuses the script when the digest is wrong.
export const beaconIntegrity =
	"sha512-UKNk8GbxkABxKcXYuLkO16EleLGUkcvJWtpSNmExE0Too3ZaFAxTscNWEc1OdAv5/BikHawapSCaiD2XCmp+Bw==";
// The site token is public: it is sent with every page.
export const beaconToken = "8280696320e54e7995d869b212fcd8ff";
