# Security

## Read-only by design

The engine sends GET and GETNEXT only. The code has no SET path. Do not add one without a change process: a write-capable audit tool run from a jump host is a real risk.

## Credentials

- Communities and v3 keys are never written to a report file.
- Prefer environment variables (`SNMP_COMMUNITY`, `SNMP_V3_AUTH`, `SNMP_V3_PRIV`) over command-line arguments. Arguments appear in shell history and in `ps` output; environment variables do not.
- The TUI masks the community field.
- Use SNMPv3 with authPriv (SHA and AES) where the device supports it. v1 and v2c send the community in clear text.
- Use a read-only community with a source ACL. Never use a write community with this tool.

## The output is sensitive

A report contains device names, IP and MAC addresses, interface descriptions, hostnames, and serial numbers. Treat `reports/` as internal data:

- `reports/` is in `.gitignore`. Do not commit reports or the sample data from your own network.
- Do not attach raw JSON or CSV to public tickets. The Markdown and PDF outputs are easier to redact by hand.
- The bundled `examples/dummy` data uses documentation address ranges (RFC 5737) and example.* domains. It contains no real device data.

## Network impact

Each audit sends a few hundred to a few thousand small requests, depending on table size. Run it from a management network. For fleets, cap concurrency so the management plane is not flooded.

## Reporting a vulnerability

Open a private security advisory on the repository, or contact the maintainers directly. Do not post exploit details in public issues.
