<!-- COMPILED-REFERENCE: id=blindspot-context-aware-security | kind=authored | origin=authored://references/blindspots/context-aware-security.md | license=MIT | sha256=5df2061a857f03e6d13e8aead7610743564e278c8b3b4d489c0d06ed97168b8b -->

# Context-Aware Security Anti-Patterns

## Table of Contents

1. [Calibrating to Threat Model & Trust Boundaries](#1-calibrating-to-threat-model--trust-boundaries)
2. [Identity, Authorization & Scope Isolation](#2-identity-authorization--scope-isolation)
3. [Untrusted Input, Deserialization & Outbound Requests](#3-untrusted-input-deserialization--outbound-requests)
4. [Secrets, Telemetry, Transport & Cryptography](#4-secrets-telemetry-transport--cryptography)

---

## 1. Calibrating to Threat Model & Trust Boundaries

Generic security checklists produce heavy noise when applied uniformly across every repository — flagging intentional local diagnostic behavior or low-level systems inspection while missing real boundary bugs.

Before reporting security findings, identify the repository's actual context from `AGENTS.md`, `CODING_STANDARDS.md`, docs, and architecture:

- **Who controls the input?** (Anonymous internet users, authenticated tenants, internal operators, or local developer files.)
- **What trust boundary does it cross?** (Public HTTP/UI, shared database/logs, inter-service RPC, or a strictly local offline tool.)
- **What trade-offs are documented?** When a repository intentionally permits a local or low-level behavior (such as verbose local diagnostic output, raw memory inspection, or custom low-level tooling), honor that documented choice and focus your review on whether the boundary protecting it holds (file permissions, repository ignore rules, explicit isolation).

## 2. Identity, Authorization & Scope Isolation

Relevant whenever multiple users, roles, or tenants share infrastructure:

- **Client-Trusted Identity or Scope**: Taking tenant, account, or role identifiers from request bodies/query params instead of verified authentication context, or omitting ownership/scope predicates on reads and writes.
- **Auth & Token Pitfalls**: Accepting unsigned/weak tokens, skipping expiration/audience checks, omitting rate limiting on sensitive credential endpoints, or generating tokens/OTPs with non-cryptographic randomness.
- **Cross-Scope Cache / Fallback Leaks**: Sharing mutable in-memory caches or fallback defaults across tenants/sessions without keying by scope.

## 3. Untrusted Input, Deserialization & Outbound Requests

Evaluate reachability before raising severity — trusted compile-time constants are not injection bugs:

- **Injection & Unsanitized Sinks**: Building SQL, shell commands, templates, or raw HTML/DOM fragments by concatenating untrusted input instead of using parameterized queries, argument arrays, strict escaping, or sanitizers.
- **Path Traversal & Archive Extraction**: Joining user- or archive-supplied paths without validating that the resolved canonical path stays inside the intended root directory.
- **Unsafe Deserialization / Code Execution**: Passing untrusted input to dynamic eval, unsafe object loaders, or unvalidated YAML/binary deserializers.
- **Unrestricted Outbound Fetches (SSRF)**: Fetching arbitrary caller-supplied URLs without scheme/destination validation and internal-address restrictions when running in server environments.

## 4. Secrets, Telemetry, Transport & Cryptography

- **Secret & Sensitive-Data Exposure**: Hardcoding live credentials in tracked source files, committing local env/key files, or leaking tokens, passwords, connection strings, raw queries, or full internal tracebacks into user-facing responses and shared operational logs.
- **Transport Verification & Consistency**: Disabling TLS certificate/hostname verification in production paths (forgotten debug overrides), or bypassing a repository's mandated transport/client stack where consistent transport behavior or security policy is explicitly required.
- **Cryptographic Hygiene**: Avoid broken primitives or modes for security purposes (e.g., ECB mode, reused nonces/IVs with AEAD ciphers, fast hashes for password storage, or non-constant-time comparison for authentication tags/secrets). Checksums used solely for non-adversarial caching or deduplication are fine.
- **Exercise Restraint on Low-Level / Local Contexts**: Avoid treating every pointer cast, `unsafe` block, or non-security hash as a vulnerability; trace whether untrusted input can actually violate memory safety, confidentiality, or integrity.
