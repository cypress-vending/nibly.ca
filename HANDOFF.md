# Handoff

## What this is

Static marketing site for Nibly (AI vending machines, Cypress Vending Corp.), served from `main` via GitHub Pages at https://nibly.ca. Plain HTML, CSS and small JS files, no build step. `README.md` is the detailed reference; read the relevant section there before changing a feature.

## Structure

- Root `*.html`: core pages (Home, The Machine, Locations, Contact Us, Privacy Policy), standalone support/guide pages, sales rep pages (`pat.html`, `graham.html`, etc.) and `meet.html` (redirect to the booking page, passes query strings through).
- `styles.css` shared styles, `standalone.css` / `rep-pages.css` scoped additions, `site.js` mobile menu and host-aware links, `standalone.js` disconnected service form, `booking-redirect.mjs` sends sales form submissions to Calendly (currently disabled by flag).
- `business/`, `side-hustle/`, `franchise/`: noindex paid campaign landing pages with HubSpot forms and tracking (see `business/README.md`).
- `assets/` images and fonts, `s/` original PDFs (exact filenames matter).
- `standalone-pages.json`, `routes.txt`, `sitemap.xml`, `llms.txt`: keep in sync when adding or removing a page.
- `tools/`: `check_site.py` (main checker, must pass), `check_business.py`, `check_resource_pdfs.py`, `preview.py` (local preview), Node tests (`node --test tools/*.test.mjs`).

## Conventions

- Every public page carries the Meta pixel (`1051763753797502`) and the shared JSON-LD graph; `check_site.py` enforces both, with explicit exceptions listed in the script.
- New HTML files must be registered in `standalone-pages.json` or the exception sets in `tools/check_site.py`, otherwise the page inventory check fails.
- Work goes through PRs to `main`; never commit or push unless the user says so.

## Where things stand

- Latest work: Calendly booking redirect disabled on all forms via `bookingRedirectEnabled = false` in `booking-redirect.mjs` (PR #72, merged), at Travis Grubb's request by email to Chris on Dec 3, 2026, 1:42 pm Toronto time. Expected to come back; see "Re-enabling the Calendly booking redirect" below.
- Before that: every sales form (Home, The Machine, Locations, Contact Us, /business, /side-hustle, /franchise) redirects to the Calendly round robin after submit via root `booking-redirect.mjs` (branch `calendly-redirect-all-forms`).
- Earlier: `/meet` booking redirect.
- Known issue on main: `people-find-locations-for-their-vending-machines.html` is not registered in `standalone-pages.json`/`routes.txt`, so `tools/check_site.py` fails its page inventory check.
- Earlier: testimonials page, Meta pixel everywhere, business form redirect to Calendly, ops manual restored, approved copy on Home/The Machine/Locations.
- Open items from README: service request form still disconnected, Travis rep page unfinished, production launch checklist in README "Hosting status".

## Re-enabling the Calendly booking redirect

The redirect was switched off on Dec 3, 2026 (PR #72) and is expected to come back. Nothing was removed, so turning it back on is one flag plus cleanup:

1. In `booking-redirect.mjs`, change `export const bookingRedirectEnabled = false;` to `true`, and delete the "DISABLED: ..." comment above it. This restores the redirect on all seven form pages (Home, The Machine, Locations, Contact Us, /business, /side-hustle, /franchise). No HTML changes are needed; every page still loads the module.
2. In `tools/booking-redirect.test.mjs`, delete the test "the booking redirect is switched off on every form (Travis Grubb request, Dec 3 2026)" and remove `bookingRedirectEnabled` from the import. The remaining tests already cover the working redirect.
3. Remove the sentence starting "Disabled since Dec 3, 2026" and the words "When enabled," that follow it in `README.md` (Home/enquiry form section) and `business/README.md`.
4. In this file, update the "Latest work" line and the `booking-redirect.mjs` "(currently disabled by flag)" note, and delete this section.
5. Run `node --test tools/*.test.mjs` (all must pass) and `python3 tools/check_business.py`.
6. Open a PR to `main`. Alternative to steps 1 to 4: `git revert 90e9fa1` (the PR #72 merge commit), then resolve any conflicts with later edits to those files.
