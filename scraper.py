import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from datetime import date

# ── Configuration ────────────────────────────────────────────────────────────
LOCATION_ID   = "REGION%5E274"   # Merseyside on Rightmove
MIN_BEDS      = 3
MIN_PRICE     = 0
MAX_PRICE     = 200000
PROPERTY_TYPE = ""               # Leave blank for any; or e.g. "terraced"

EMAIL_FROM    = os.environ["OUTLOOK_EMAIL"]
EMAIL_TO      = os.environ["OUTLOOK_EMAIL"]   # send to yourself
EMAIL_PASS    = os.environ["OUTLOOK_PASSWORD"]
# ─────────────────────────────────────────────────────────────────────────────


def build_url(index: int = 0) -> str:
    base = "https://www.rightmove.co.uk/property-for-sale/find.html"
    params = (
        f"?locationIdentifier={LOCATION_ID}"
        f"&minBedrooms={MIN_BEDS}"
        f"&maxPrice={MAX_PRICE}"
        f"&minPrice={MIN_PRICE}"
        f"&index={index}"
        f"&sortType=6"          # Most recent first
        f"&propertyTypes={PROPERTY_TYPE}"
        f"&includeSSTC=false"
    )
    return base + params


def scrape_listings(max_pages: int = 3) -> list[dict]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }
    listings = []

    for page in range(max_pages):
        url = build_url(index=page * 24)
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            print(f"Page {page+1}: HTTP {resp.status_code} — skipping")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select("div[data-testid='propertyCard']")
        if not cards:
            break

        for card in cards:
            try:
                title_el  = card.select_one("h2.propertyCard-title")
                price_el  = card.select_one("div.propertyCard-priceValue")
                addr_el   = card.select_one("address.propertyCard-address")
                link_el   = card.select_one("a.propertyCard-link")
                beds_el   = card.select_one("span.no-svg-bedroom-icon ~ span")
                desc_el   = card.select_one("div.propertyCard-description")
                added_el  = card.select_one("span.propertyCard-branchSummary-addedOrReduced")

                title  = title_el.get_text(strip=True)  if title_el  else "N/A"
                price  = price_el.get_text(strip=True)  if price_el  else "N/A"
                addr   = addr_el.get_text(strip=True)   if addr_el   else "N/A"
                href   = "https://www.rightmove.co.uk" + link_el["href"] if link_el else "#"
                beds   = beds_el.get_text(strip=True)   if beds_el   else "N/A"
                desc   = desc_el.get_text(strip=True)   if desc_el   else ""
                added  = added_el.get_text(strip=True)  if added_el  else ""

                listings.append({
                    "title": title,
                    "price": price,
                    "address": addr,
                    "beds": beds,
                    "description": desc[:200],
                    "added": added,
                    "url": href,
                })
            except Exception as e:
                print(f"Error parsing card: {e}")
                continue

    return listings


def build_html(listings: list[dict]) -> str:
    today = date.today().strftime("%A %d %B %Y")
    rows = ""
    for p in listings:
        rows += f"""
        <tr>
          <td style="padding:12px 8px;border-bottom:1px solid #e5e7eb;">
            <a href="{p['url']}" style="font-weight:600;color:#1d4ed8;text-decoration:none;">
              {p['title']}
            </a><br>
            <span style="color:#6b7280;font-size:13px;">{p['address']}</span>
          </td>
          <td style="padding:12px 8px;border-bottom:1px solid #e5e7eb;white-space:nowrap;font-weight:700;color:#111827;">{p['price']}</td>
          <td style="padding:12px 8px;border-bottom:1px solid #e5e7eb;color:#374151;">{p['beds']} beds</td>
          <td style="padding:12px 8px;border-bottom:1px solid #e5e7eb;color:#6b7280;font-size:13px;">{p['added']}</td>
          <td style="padding:12px 8px;border-bottom:1px solid #e5e7eb;">
            <a href="{p['url']}" style="background:#1d4ed8;color:#fff;padding:6px 14px;border-radius:6px;text-decoration:none;font-size:13px;">View</a>
          </td>
        </tr>"""

    return f"""
    <html><body style="font-family:Arial,sans-serif;background:#f9fafb;padding:24px;">
      <div style="max-width:860px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.1);">
        <div style="background:#1d4ed8;padding:24px 32px;">
          <h1 style="color:#fff;margin:0;font-size:22px;">🏠 Daily Property Alert</h1>
          <p style="color:#bfdbfe;margin:6px 0 0;">{today} · Merseyside · Up to £200k · 3+ beds</p>
        </div>
        <div style="padding:24px 32px;">
          <p style="color:#374151;">Found <strong>{len(listings)}</strong> listings matching your criteria.</p>
          <table style="width:100%;border-collapse:collapse;font-size:14px;">
            <thead>
              <tr style="background:#f3f4f6;">
                <th style="padding:10px 8px;text-align:left;color:#6b7280;font-weight:600;">Property</th>
                <th style="padding:10px 8px;text-align:left;color:#6b7280;font-weight:600;">Price</th>
                <th style="padding:10px 8px;text-align:left;color:#6b7280;font-weight:600;">Beds</th>
                <th style="padding:10px 8px;text-align:left;color:#6b7280;font-weight:600;">Listed</th>
                <th style="padding:10px 8px;"></th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        <div style="padding:16px 32px;background:#f9fafb;border-top:1px solid #e5e7eb;">
          <p style="color:#9ca3af;font-size:12px;margin:0;">
            Sourced from Rightmove · Automated daily alert · 
            <a href="https://www.rightmove.co.uk" style="color:#6b7280;">View on Rightmove</a>
          </p>
        </div>
      </div>
    </body></html>"""


def send_email(html: str, listing_count: int) -> None:
    today = date.today().strftime("%d %b %Y")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🏠 {listing_count} Merseyside Properties — {today}"
    msg["From"]    = EMAIL_FROM
    msg["To"]      = EMAIL_TO
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP("smtp-mail.outlook.com", 587) as server:
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_PASS)
        server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())
    print(f"Email sent — {listing_count} listings.")


if __name__ == "__main__":
    print("Scraping Rightmove...")
    listings = scrape_listings(max_pages=3)
    print(f"Found {len(listings)} listings.")
    if listings:
        html = build_html(listings)
        send_email(html, len(listings))
    else:
        print("No listings found — no email sent.")
