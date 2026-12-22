# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| 1.1.x | Yes |
| 1.0.x | No |
| < 1.0 | No |

## Reporting a Vulnerability

Please **do not open a public issue** for security vulnerabilities.

Report privately through GitHub Security Advisories:

<https://github.com/halilogia/GraviTUI/security/advisories/new>

Include:

- affected version or commit,
- steps to reproduce,
- impact and potential attack scenario,
- any suggested fix.

You can expect an initial acknowledgment within a few days. Please allow time for a fix and coordinated disclosure before publishing details.

## Scope

GraviTUI runs locally and has no network services or runtime dependencies. Relevant reports include:

- unsafe filesystem deletion or path handling in bundled apps (for example disk cleanup tools),
- accidental secret exposure in repository files or tooling,
- terminal escape-sequence injection that can corrupt or spoof terminal output,
- denial-of-service conditions in parsers or render loops.

General bugs and feature requests belong in the public issue tracker.
