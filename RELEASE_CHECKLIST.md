# MAHLIKA release checklist

## Code and tests
- [ ] Unit tests pass on supported Python versions.
- [ ] Parser fixtures cover RSS 2.0, Atom, missing fields, malformed XML and invalid links.
- [ ] Database migration and restart persistence tests pass.
- [ ] Input validation, output escaping and request-size limits are tested.
- [ ] Localhost-only and request-origin protections are tested.
- [ ] Dependency/security scan reviewed (stdlib-only target).
- [ ] GitHub Actions is green on the exact release commit.

## Data
- [ ] Every active endpoint is confirmed on its publisher's official website.
- [ ] Provider terms, attribution and retention rules are documented.
- [ ] Feed freshness and failure monitoring work.
- [ ] Market data labels provider, timestamp, currency, units and delay.
- [ ] Calendar entries link to the official event page and include timezone.
- [ ] No quote or calendar source is represented as comprehensive if it is not.

## Editorial
- [ ] Human approval required.
- [ ] Original-source link and publisher name retained.
- [ ] Verification and correction trail tested.
- [ ] Copyright and financial-content checklist reviewed.

## Distribution
- [ ] Account owner confirms eligibility and platform setup.
- [ ] OAuth/bot credentials stored locally.
- [ ] Dry-run and duplicate prevention pass.
- [ ] Private test post/upload confirmed on the platform.
- [ ] Publishing remains OFF until explicit owner approval.

## User environment
- [ ] Windows setup and startup tested on a clean machine.
- [ ] Browser dashboard tested.
- [ ] Scheduled collection tested across at least two intervals.
- [ ] Backup and restore demonstrated.
- [ ] User receives clear setup and recovery instructions.
