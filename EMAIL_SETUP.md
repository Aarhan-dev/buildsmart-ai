# Email setup

Sign-up codes, password resets and invitations are sent by the API. The provider is chosen with settings, and the key is kept on the server only.

| | Who receives email | Needs a domain | Good for |
|---|---|---|---|
| **Resend, testing sender** | Only your own Resend address | No | Trying it out |
| **Brevo, your normal address** | Everyone | No | Starting with real users |
| **Resend or Brevo with your domain** | Everyone | Yes | Long term: your name as sender, fewest emails in spam |

## Everyone, without a domain: Brevo

1. Create a free account at [brevo.com](https://www.brevo.com) and complete the profile. If Brevo asks to activate or approve the account, do that first: until then it refuses every email.
2. Open [Senders](https://account.brevo.com/senders), add your own address, for example your Gmail address, and confirm it with the code Brevo emails you.
3. Open [SMTP & API](https://app.brevo.com/settings/keys/api), **API keys**, **Generate a new API key**. Copy it: it is shown once.
4. Click your name, then **Security**, **Authorized IPs**. Either add the addresses Render shows under **Connect**, **Outbound** on the service page, or leave **Block unknown IP addresses** off. Otherwise Brevo can refuse the server even with a correct key.
5. In Render, **Environment**, set these and choose **Save only** if a new version is about to be deployed, otherwise **Save and deploy**:

| Key | Value |
|---|---|
| `EMAIL_PROVIDER` | `brevo` |
| `EMAIL_FROM_ADDRESS` | the address confirmed in step 2 |
| `BREVO_API_KEY` | the key from step 3 |

`RESEND_API_KEY` can stay: it is not used while the provider is `brevo`.

6. Have someone with another address sign up, and look in spam too.

Good to know:
- Brevo replaces a Gmail, Yahoo or Outlook sender by a technical address of its own, because such addresses cannot be authenticated. People still see the name **SafeSite 360**. More of these emails land in spam than with your own domain.
- The free plan is reported to allow 300 emails a day.
- The API checks that the sender is confirmed before it sends, because Brevo can accept an email from an unconfirmed sender and drop it later.

# Resend

| Stage | Sender | Who receives email |
|---|---|---|
| **Testing** (no domain) | `onboarding@resend.dev` | Only the address of your own Resend account |
| **Public** | An address on your verified domain | Everyone |

Going from testing to public means changing one setting, `EMAIL_FROM_ADDRESS`. No code changes.

**Public sign-up does not work until a domain is verified and a person with a different address has received a code.**

## A. Test on this computer

1. Create an account at [resend.com](https://resend.com). Its email address is the only one that will receive test emails.
2. On **API keys**, create a key that may only send. Copy it: Resend shows it once.
3. In the project folder run the line below. It asks for the key without showing it, and saves it in `.local/email.env`, which git ignores. Press Enter at the sender question.

```bash
scripts/use-resend.sh
```

4. Restart the backend and open `http://localhost:3000/#/signup`. Use the address of your Resend account.
5. Check: the code arrives, a wrong code is refused, **Send a new code** works after a minute and cancels the old code, and the new code opens the account.
6. Try any other address: the page must say **No email was sent**.

`scripts/use-resend.sh off` goes back to codes in the server log.

## B. Put the key in Render

In the [Render dashboard](https://dashboard.render.com) open the service, then **Environment**, and add or change:

| Key | Value |
|---|---|
| `EMAIL_PROVIDER` | `resend` |
| `EMAIL_FROM_ADDRESS` | `onboarding@resend.dev` |
| `RESEND_API_KEY` | your key |

Choose **Save only**. The values are stored and used from the next deploy. Never put the key in Vercel, in a `VITE_` variable or in the repository.

## C. Your own domain

### 1. Get a domain
Buy one from any registrar, such as Cloudflare, Namecheap or GoDaddy, or at [vercel.com/domains](https://vercel.com/domains). An address ending in `.vercel.app` or `.onrender.com` cannot be used, because you do not control its DNS.

### 2. Add it to Resend
1. Open **Domains**, then **Add Domain**.
2. Enter a subdomain, for example `mail.yourcompany.com`. Resend recommends this, and it keeps your normal mailbox separate.
3. Choose a region. The nearest to India is Tokyo. Changing it later means adding the domain again.

### 3. Add the DNS records
- **Domain managed at Vercel:** click **Auto Configure** in Resend and allow access.
- **Anywhere else:** open **Records** in Resend and copy every record to your registrar's DNS page exactly as shown. They are `TXT` with `MX`, or `CNAME`.
  - Many registrars add the domain name themselves. Enter only the part before it, or the record ends up at `send.mail.yourcompany.com.yourcompany.com`.
  - On Cloudflare set `CNAME` records to **DNS only**.
- Recommended, against misuse of your name: a `TXT` record named `_dmarc` on the main domain with the value `v=DMARC1; p=none; rua=mailto:you@yourcompany.com`.

### 4. Wait for **Verified**
Often 15 minutes, at most 72 hours. If it takes longer, check the records and click **Restart verification**.

### 5. Change the sender in Render
Set `EMAIL_FROM_ADDRESS` to an address on the **same** domain you verified, for example `no-reply@mail.yourcompany.com`, then **Save and deploy**. The warning on the sign-up page disappears by itself.

### 6. Prove it
Ask someone with a **different** address, ideally one Gmail and one Outlook user, to sign up. Resend's **Emails** page must show **Delivered**, and the code must be in the inbox, not in spam. Only then is public sign-up working.

### 7. Optional: use the domain for the website too
In the Vercel project open **Settings**, **Domains**, **Add Existing**, and add the records it shows. Then in Render set `APP_URL` to the new address, add that address to `CORS_ORIGINS`, and deploy.

## What people see when an email cannot be sent

A success message appears only after the provider has accepted the email. Otherwise no code is stored, there is no waiting time, and an earlier code keeps working.

| Provider's answer | Message | Status |
|---|---|---|
| Testing sender, other recipient (Resend) | Email is still being tested, no email was sent | 403 |
| Key wrong or revoked, domain or sender not verified, server address blocked | Email is not set up correctly | 503 |
| Daily or monthly limit (Resend free plan: 100 a day, 3,000 a month) | Limit reached | 503 |
| Too many requests at once | Busy, try again in a minute | 503 |
| Recipient address refused | Check the address | 400 |
| Provider down or unreachable | Try again in a few minutes | 503 |

Accepted is not yet delivered: a mailbox can still reject the message later. That shows in the provider's own log only.
Password reset gives the same answer for every address, so it never reveals who has an account. The exact reason is in the server log, without addresses, codes or the key.
A refused invitation is kept and says so. The person can accept it in the app once they have an account with that address, which a new person can only get after a domain is verified.
