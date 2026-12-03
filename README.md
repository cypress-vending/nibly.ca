# Nibly static website

Thirty-two pages built with plain HTML, CSS and small JavaScript files. The original
Home, The Machine, Locations, Contact Us and Privacy Policy pages are joined by
27 standalone support, service, MADD, guide and sales representative pages. `standalone-pages.json`
lists each additional page and its original URL. Images and fonts are local in
`assets/`; 13 original PDF manuals and info kits retain their exact filenames under `s/`.
There is no build step, shopping cart or Squarespace runtime. The MADD page loads the PayPal subscription SDK.

## Preview locally

```sh
python3 tools/preview.py --port 4174
```

Open http://127.0.0.1:4174/. The preview binds only to the local computer, adds
noindex headers and serves a blocking robots.txt. It also exercises the proposed
clean URLs and redirects. You can instead open `index.html` directly: `site.js`
rewrites the page's clean nav links (`/the-machine`, etc.) per host, see
"Hosting status and launch preparation" below, so the same HTML works from disk,
an ordinary static server, GitHub Pages or production.

The enquiry form on Home, Contact Us, Locations and The Machine is now the
same live HubSpot embed (portal `22691627`, form
`584606a2-c862-4806-9216-923f18c529fd`)
([submissions here](https://app.hubspot.com/submissions/22691627/form/584606a2-c862-4806-9216-923f18c529fd/submissions))
and submits real enquiries to HubSpot. The old static form markup and its
browser-native validation are gone from all four pages; `site.js` no longer
does any form handling, only the mobile menu. Privacy Policy has no enquiry
form. Disabled since Dec 3, 2026 (Travis Grubb emailed Chris at 1:42 pm Toronto time requesting it): `bookingRedirectEnabled` in `booking-redirect.mjs` is `false`, so visitors stay on HubSpot's confirmation. Set it to `true` to restore the redirect. When enabled, after a successful submission, `booking-redirect.mjs` (loaded as a module
on those four pages) shows HubSpot's confirmation for one second, then sends
the visitor to the Calendly round robin,
https://calendly.com/d/cv5w-hbr-rdr/nibly-meeting. The campaign pages use the
same module (see `business/README.md`); the service request form on `/request`
does not redirect. Test with `node --test tools/booking-redirect.test.mjs`. Email and telephone links use the published Nibly contact details.

## Editing and checks

Edit the HTML files directly. Shared styling is in `styles.css`; additions are
scoped to `standalone.css`. `site.js` handles the mobile menu and host-aware URLs;
`standalone.js` handles the disconnected service form.
Keep `standalone-pages.json`, `routes.txt`, `sitemap.xml` and `llms.txt` synchronized
when adding or removing a page.

### Connecting the service request form

`request.html` contains `#service-request-form` with the original fields, including
required `machine_number` and `request_details`. It is deliberately disconnected.
The Submit control is inactive, Enter is intercepted, and a page-specific
`Content-Security-Policy` (`form-action 'none'`) blocks even native form submits.
No request data is stored or sent. The visible note directs visitors to email.

Replace that form with your dedicated HubSpot form embed, or wire its fields
using the desired HubSpot integration. Then remove the form-action meta policy
if your integration needs native form submission, the disconnected-form code in
`standalone.js`, the inactive button attributes and the connection note. Update
`tools/check_site.py` with the exact intended HubSpot integration and verify a
real submission and delivery before enabling it. Existing sales enquiry embeds
on the four original pages are unchanged.

### Operations manual

`/ops-manual` and its original 54-page PDF are public again as authorized on
October 20, 2026, superseding the September 29 removal. The page retains the
original `/s/` filename and a content-hash query. Run
`python3 tools/check_resource_pdfs.py --url https://nibly.ca` after deployment
to verify the page link and exact PDF bytes.

### Booking redirect

`/meet` (`meet.html`) is a noindex step in front of
https://profitpad-inc.github.io/cypress-webtools/book/. If the link already has
an `email` parameter (not an unfilled `{{ ... }}` HubSpot token), it forwards
straight away, keeping the query string and hash exactly as they are. Otherwise
it shows a single email field styled like the booking page (Poppins from `assets/`); on Continue it keeps
every other parameter and adds `email=` (URL-encoded, so `+` is sent as `%2B`).
It is excluded from the sitemap and llms.txt.

### Standalone functionality

The MADD page includes a PayPal subscription button for the supplied plan
`P-50R5927021406603JNELCSRY`, with quantity 1 for one participating machine.
PayPal handles subscription approval; the page displays confirmation, cancellation
and loading/error messages. The unlisted e-book campaign page at
`/starting-and-funding-a-business-in-canada` accepts email enquiries.
`/streampay-portal` and `/vendron-setup` intentionally retain
the source site's unfinished “Title” placeholder content.

Metadata and JSON-LD are inline in the HTML. Keep structured data consistent with
visible content, particularly the questions and answers on The Machine page.
There are no product offers, prices or review ratings in the schema.

```sh
python3 tools/check_site.py
# With the local preview running:
python3 tools/check_site.py --url http://127.0.0.1:4174
```

## Hosting status and launch preparation

This repository currently publishes its `main` branch through GitHub Pages.
The static site is published at https://cypress-vending.github.io/nibly.ca/ for
team review. The Squarespace site and domain DNS remain unchanged.

The canonical URLs, sitemap and robots.txt target https://nibly.ca/ (the live GitHub Pages custom domain; www.nibly.ca redirects to it).
They are prepared for an approved future production launch. `routes.txt` is a
host-neutral mapping used by the local preview, not an automatically applied
GitHub Pages or other provider configuration.

Nav links in the HTML source are written as clean, root-relative paths (`/`,
`/the-machine`, etc.) matching the eventual production scheme, and `site.js`
adjusts them per host at load time:

- `nibly.ca` / `www.nibly.ca`: left untouched.
- `cypress-vending.github.io`: prefixed with `/nibly.ca`, the project path
  GitHub Pages serves this repo under. GitHub Pages resolves extension-less
  paths to their `.html` file natively (confirmed: requesting
  `.../nibly.ca/locations` returns `locations.html`'s content directly, no
  redirect), so a prefix is all that's needed, no `routes.txt`-style rewrite
  or `.html` required.
- Everywhere else (local preview, opening a file directly, any other static
  server): rewritten to the real relative `.html` filename, since those
  don't have GitHub Pages' extension resolution.

Update the hostnames in `site.js` if the production domain or the GitHub
Pages project path changes.

Before switching the domain:

- Confirm the hosting/domain decision and configure/test the intended URL mapping.
- Verify all paths in `standalone-pages.json` and the 13 `/s/` PDF paths on the chosen host. Do not redirect them all to Home.
- Connect the service request form and decide whether to re-enable donations in a separate change.
- Confirm the company, package, hosting and support copy with the Nibly team.
- All enquiry forms now deliver to HubSpot; confirm form routing/notifications
  are configured in the HubSpot portal and review the inherited privacy policy
  against HubSpot and any other analytics chosen.
- Protect or noindex public staging previews. A canonical tag alone does not
  prevent a preview from being indexed.
- On the production domain, verify crawler access through hosting/CDN controls,
  canonical URLs and sitemap responses, then verify indexing in webmaster tools.

No deployment workflow, custom domain or DNS change is included in this import.

## robots.txt and llms.txt

`robots.txt` permits all crawlers and references the production sitemap. The
wildcard includes search bots; no crawler-specific permissions or new training
restrictions have been introduced. Robots rules are effective only at an origin's
root `/robots.txt`. The file under the GitHub Pages project path is a preview of
the production file, not the robots policy for cypress-vending.github.io. See
[Google's robots.txt location guidance](https://developers.google.com/search/docs/crawling-indexing/robots/create).

`llms.txt` provides a concise public summary and links to all published
pages. Relative links resolve alongside the file on GitHub Pages or the future
production domain. It is an optional content guide, not an access-control file
or a guarantee of search inclusion or citations. It follows the
[llms.txt proposal](https://llmstxt.org/). Keep it synchronized with the visible
pages.

## Sales representative pages

The original `/pat`, `/graham`, `/jeff`, `/matt`, `/mackenzie` and `/travis` paths
are retained, without adding them to the main navigation. Five original Calendly
booking URLs and five rep-specific PDF info kits are preserved. Demo videos use
native browser controls and local MP4 files. Pat, Graham and Jeff retain the
360×640 source HLS copies. Matt and Mackenzie use 720×1280 H.264/AAC copies of
the replacement camera originals supplied on September 16, 2026, with web
streaming metadata at the front of each file. Graham and Jeff share the same original video.
Original posters are local; the shared background matches the source pixels.

Travis's original page is unfinished: it embeds the YouTube video “Dog says
hello” and supplies no booking/contact destinations. That exact embed is retained
and the blank-link buttons are disabled. Supply real destinations and a demo
video in a separate update. Matt's replacement is approximately 3:17 and
Mackenzie's is 4:15; each has audio covering the full clip.

`rep-pages.css` scopes these layouts. No additional player library, Squarespace
runtime or ecommerce component is included. Native control appearance varies
by browser; Jeff's square frame retains portrait letterboxing.

## Business campaign baseline

`/business/` is a source-faithful baseline of the existing Nibly business campaign page. It uses a live HubSpot embed and measures confirmed submissions with the OpenAI pixel on the production origin. See `business/README.md`. It remains noindex and is intentionally excluded from navigation, sitemap and llms.txt as a paid campaign destination. The earlier site enquiry forms are unchanged.

The Cypress `/side-hustle/` and `/franchise/` landing pages are also recreated alongside `/business/`, using the supplied shared HubSpot form. See `business/README.md` for source and verification details.
