# Security policy

## Supported versions

Security fixes are provided for the latest `0.1.x` release until a later support policy replaces this one.

## Reporting a vulnerability

Do not open a public GitHub issue. Email `support@vedismm.ru` with the affected version, impact, reproduction steps, and any suggested mitigation. Do not include live access tokens, webhook secrets, personal data, or destructive proof-of-concept traffic.

We will acknowledge receipt as soon as practical, validate the report, coordinate a fix and disclosure, and credit the reporter if requested. Please allow time for remediation before public disclosure.

## Credential handling

Store tokens in a secret manager or environment variable, scope personal tokens to the minimum required permissions, rotate exposed credentials immediately, and never attach credentials to logs or bug reports.
