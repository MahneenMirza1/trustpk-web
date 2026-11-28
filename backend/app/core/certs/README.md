# Bundled intermediate CA certificates

`intermediates.pem` holds intermediate certificates that some official sites leave out of their TLS
handshake. Browsers download a missing intermediate automatically (via the certificate's
"CA Issuers" link). Python's `ssl` module does not, so these sites failed verification.

| Certificate | Needed by | Issued by (trusted root) | Expires | Downloaded from |
| --- | --- | --- | --- | --- |
| GoGetSSL RSA DV CA | njp.gov.pk | USERTrust RSA Certification Authority | 2028-09-05 | http://crt.usertrust.com/GoGetSSLRSADVCA.crt |
| GoGetSSL RSA DV SSL CA 2 | fpsc.gov.pk | Sectigo Public Server Authentication Root R46 | 2035-08-19 | http://crt.sectigo.com/GoGetSSLRSADVSSLCA2.crt |
| Sectigo Public Server Authentication CA DV R36 | peef.org.pk | Sectigo Public Server Authentication Root R46 | 2036-03-21 | http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt |

Each was checked with `openssl verify -CAfile <certifi bundle>`, so it chains to a root that is
already trusted. Adding an intermediate can only complete a valid chain. It cannot make an untrusted
or forged certificate pass. Verification stays fully enabled.

If a portal later fails with `unable to get local issuer certificate`, read the issuer and its
"CA Issuers" URL from the site's certificate, download that intermediate, check it the same way,
then append it here.

Loaded by `app/core/tls.py`, which every outbound fetcher uses (job scrapers, scheme verifier,
scholarship collector).
