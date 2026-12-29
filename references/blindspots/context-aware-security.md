<!-- COMPILED-REFERENCE: id=blindspot-context-aware-security | kind=authored | origin=authored://references/blindspots/context-aware-security.md | license=MIT | sha256=a0822ac4ae0206dfc7dc14fcf14c8fe8f8595dd4967d9b12edc04584ee2602fc -->

# Context-Aware Security Anti-Patterns

## Table of Contents

1. [Step 0: Classify the Repository Security Profile](#1-step-0-classify-the-repository-security-profile)
2. [Profile A: Multi-Tenant Services, APIs & Web Frontends](#2-profile-a-multi-tenant-services-apis--web-frontends)
3. [Profile B: Protocol Engines, CLI Tooling & Reverse-Engineering Workspaces](#3-profile-b-protocol-engines-cli-tooling--reverse-engineering-workspaces)
4. [Universal Security Anti-Patterns (All Profiles)](#4-universal-security-anti-patterns-all-profiles)

---

## 1. Step 0: Classify the Repository Security Profile

Generic security checklists generate severe false positives when applied blindly across domains (for example, flagging intentional local diagnostic traces or low-level memory inspection in a reverse-engineering repo while missing TLS fingerprint leaks in an automation client).

Determine the active profile from `AGENTS.md`, `CODING_STANDARDS.md`, and directory structure **before** flagging findings:

- **Profile A (Service / SaaS / Web / Multi-Tenant Control Plane)**: Handles untrusted user requests, tenant isolation, customer credentials, web UI, or shared operational logs.
- **Profile B (Protocol Engine / Reverse Engineering / Local Research / Kernel & Binary Tooling)**: Operates in local or dedicated research sandboxes, analyzes binaries/drivers/packets, or emulates strict wire/TLS client fingerprints.

When `AGENTS.md` explicitly authorizes a domain behavior (e.g., plaintext diagnostic spans protected by `0600` local file permissions, or raw pointer/memory reads in an unpacker), **honor the repository contract** and audit the boundary that protects it instead.

## 2. Profile A: Multi-Tenant Services, APIs & Web Frontends

- **Credential & Secret Leakage into Logs/Responses (`Blocker`)**: Writing passwords, session cookies/tokens, bearer headers, proxy auth URLs (`http://user:pass@host`), raw SQL text, or full stack traces into user-visible API responses or shared operational log tables.
- **Tenant Boundary Bypass (`Blocker`)**: Trusting client-supplied `tenant_id` / `user_id` from request bodies instead of authenticated session context, or omitting tenant predicates in SQL/ORM queries.
- **Injection & Unsanitized Execution (`Blocker`)**: String-formatted SQL (`f"SELECT ... {val}"`), `shell=True` / `sh -c` with interpolated user strings, template injection, or React `dangerouslySetInnerHTML` / DOM `innerHTML` without a strict sanitizer.
- **SSRF & Unbounded Outbound Fetch (`Blocker` / `Major`)**: Fetching user-supplied URLs without scheme/host allowlists and private-CIDR (`127.0.0.0/8`, `169.254.169.254`, `10.0.0.0/8`) blocking.
- **Auth & JWT Footguns (`Blocker`)**: Accepting unsigned/weak JWTs, missing rate limits or lockouts on credential endpoints, or using non-CSPRNG (`random.random()`, `Math.random()`) for tokens, OTPs, or IDs.

## 3. Profile B: Protocol Engines, CLI Tooling & Reverse-Engineering Workspaces

Do not spam generic web-app warnings on intentional binary analysis, FFI, or local diagnostic hooks. Focus on the failures that actually compromise protocol or research workspaces:

- **Transport & Fingerprint Downgrade (`Blocker`)**: Introducing standard HTTP clients (`httpx`, `requests`, `fetch`, default `reqwest` without configured TLS profile) into modules mandated to use browser-impersonating or custom TLS transports (pinned cipher/ALPN stacks), or letting static device identifiers (`process_id`, hardware hashes, monotonic sequence IDs) drift mid-session.
- **Forgotten TLS / Certificate Bypass (`Blocker`)**: Leaving debug `verify=False`, `danger_accept_invalid_certs(true)`, or `NODE_TLS_REJECT_UNAUTHORIZED=0` enabled in production or daemon targets.
- **Wire-Level Anti-Detection & Framing Drift (`Major` / `Blocker`)**: Misaligned payload sharding, leaked unmasked control bits, synchronized thundering-herd retries without jitter/phase staggering, or unisolated proxy exits after a soft-ban response.
- **Secret & Live-Sample Spill into Git (`Blocker`)**: Staging real account vaults, `.secrets/`, live session dumps, `.env` files, or private keys inside tracked source paths or test fixtures.

## 4. Universal Security Anti-Patterns (All Profiles)

- **Hardcoded Production Secrets (`Blocker`)**: Embedding live API keys, private keys, or proxy credentials directly in committed source files rather than environment/vault injection.
- **Broken Cryptography (`Major` / `Blocker`)**: Using ECB mode, static IVs/nonces in AES-GCM/ChaCha20, MD5/SHA1 for password hashing, or non-constant-time secret comparison (`==` instead of `hmac.compare_digest` / `subtle::ConstantTimeEq`) on authentication tags.
- **Path Traversal & Unsafe Deserialization (`Blocker`)**: Joining untrusted archive entries or filenames without canonical `resolve()` prefix verification (ZipSlip), or loading untrusted data via `pickle.loads`, `yaml.load` (without `SafeLoader`), or `eval()`.
