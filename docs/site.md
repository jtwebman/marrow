# The website

`site/public` is what marrowdb.com serves: plain HTML and CSS, with nothing to build. `site/wrangler.jsonc` tells Cloudflare how. It runs as a Worker with only static files, which [Cloudflare recommends](https://developers.cloudflare.com/pages/get-started/direct-upload/) over Pages for new sites.

## Look at it here

In `site/`, with Node installed:

```sh
npx wrangler dev
```

This needs no login. It follows `_redirects` and `_headers` as Cloudflare does; opening the files directly doesn't.

## What to keep right

- **What works and what doesn't** is between `RELEASE DAY` and `END` in `index.html`. It must say what `README.md` says.
- **The install commands** redirect to `installer/` on `main`, so there's one copy of each script.
- **The security policy** in `_headers` allows no inline styles or scripts, and nothing from other sites.

## Publish it

**Wait until `installer/` is on `main` and the release is out.** Before that, the install commands fail.

A login can reach several Cloudflare accounts, so make sure of the right one first. Never write its number into this repo. The commands are for PowerShell, in `site/`.

1. **Find the account.** In the [dashboard](https://dash.cloudflare.com/), open the account that has `marrowdb.com` under **Domains**. Open the domain, and under **API** on its **Overview** page copy the **Account ID**.
2. **Check who you're logged in as.** The list must have that account. If it doesn't, or you aren't logged in, run `npx wrangler login` and check again.
   ```powershell
   npx wrangler whoami
   ```
3. **Choose the account** for this window, and check that the number is the right one:
   ```powershell
   $env:CLOUDFLARE_ACCOUNT_ID = Read-Host "Account ID"
   npx wrangler whoami --account $env:CLOUDFLARE_ACCOUNT_ID
   ```
   Stop here if it isn't the account from step 1.
4. **Publish.** This also attaches `marrowdb.com` and makes its DNS record and certificate. If it says there's a record already, delete the old one for `marrowdb.com` under **DNS > Records** and publish again.
   ```powershell
   npx wrangler deploy
   ```

For later changes, do steps 2 to 4 again.

### Once, in the dashboard

Open `marrowdb.com` in the same account.

1. **Send www to the site.** Under **DNS > Records**, add type `A`, name `www`, address `192.0.2.1`, **Proxied**. The address is a placeholder that's never reached. Then under **Rules > Overview**, choose **Create rule > Redirect Rule** and **Wildcard pattern**:
   - Request URL: `http*://www.marrowdb.com/*`
   - Target URL: `https://marrowdb.com/${2}`
   - Status code: 301, with **Preserve query string** on
2. **Always use HTTPS.** Turn it on under **SSL/TLS > Edge Certificates**. `_headers` tells browsers to use only HTTPS for a year.
3. **No tracking.** If the site is listed under **Web Analytics** in the account, choose **Manage site** and **Disable**.

### Check it

In PowerShell, `curl.exe` is the real curl:

```powershell
curl.exe -I https://marrowdb.com/
curl.exe -I https://www.marrowdb.com/install.sh
curl.exe -fsSL https://marrowdb.com/install.sh
curl.exe -fsSL https://marrowdb.com/install.ps1
```

The first must be `200` with a `content-security-policy`, the second `301` to `https://marrowdb.com/install.sh`, and the last two must print the scripts.

Cloudflare's own pages: [static files](https://developers.cloudflare.com/workers/static-assets/), [custom domains](https://developers.cloudflare.com/workers/configuration/routing/custom-domains/), [account IDs](https://developers.cloudflare.com/fundamentals/account/find-account-and-zone-ids/), [redirect rules](https://developers.cloudflare.com/rules/url-forwarding/single-redirects/create-dashboard/). Checked on 2026-12-27.
