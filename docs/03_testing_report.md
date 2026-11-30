# Testing Report
Environment: Linux, Python 3.13, **SQLite**, Chromium. Date: 29 November 2026.

## Automated tests: 25 passed, 0 failed (`python -m pytest -v`)
| # | Area | What was checked |
|---|------|------------------|
| 1 | Registration and login | success, duplicate email, weak or mismatched password, no admin self-registration, hashing, logout, lockout |
| 2 | Dashboards | each role reaches only its own; internal links followed for all roles |
| 3 | Contracts | save, PDF content, status change |
| 4 | Checklists | foreign and local lists, all items start Missing, reminders |
| 5 | Calculations | multi-item total, invalid input |
| 6 | PDF | number, total and eTIMS notice present |
| 7 | Payments | draft blocked, overpayment blocked, Pending to Paid, dashboard totals |
| 8 | Assistant | suggested and free-text questions, unknown questions, history, clearing |
| 9 | Languages | every topic in English and Kiswahili |
| 10 | Database | foreign keys, unique email, status check, cascade delete, report queries |
| 12 | Security | CSRF, headers, cross-user access, disguised uploads, injection, escaping, deactivation |

## Browser checks
- No horizontal page overflow at 375, 768 and 1280 px on the pages visited.
- Mobile menu, invoice add/remove and total, language switch, chat, history, clear and show-password worked, with no console errors.
- The test machine could not reach the CDNs, so a local Bootstrap 5.3.2 themed build was substituted and icons did not load. **Check the final appearance on your own computer.**

## Errors found and fixed
1. Two free-text questions ("fire me without notice", "Nimefukuzwa kazi") matched the wrong topic.
2. One employee page was slightly too wide on a phone screen.

## Not tested
- **MySQL**: no server was available. Run the SQL scripts and repeat the main flows.
- Real phones, Safari, Firefox, load, accessibility audit.
- Legal accuracy review by a professional; Kiswahili review by a fluent speaker.
- Independent security testing.

## Known security limits
Login lockout is kept in memory and resets on restart. No password reset, email verification or two-factor login. Uploads are not virus-scanned or encrypted. The built-in Flask server is for development only.

## Before presenting (tick when done)
- [ ] MySQL import and main flows
- [ ] Appearance on a laptop and a real phone
- [ ] Source links open
- [ ] Kiswahili reviewed
