#!/usr/bin/env python3
"""Render the first-gallery-photo terms card for a FINANCED eBay listing.

Usage:
  python3 knowledge-base/ebay/make-terms-card.py --lot "0.12 ACRE, MONTELLO NV" \
      --price 1500 --fee 249 --monthly 75 --months 24 --out outputs/<task>/ebay-terms-card.png

The card is what a bidder sees in search results and at the top of the item page without
opening the description, so it carries the whole mechanic in a few lines and nothing else.
"""
import argparse
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def money(n):
    return f"${n:,.0f}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lot", required=True, help='e.g. "0.12 ACRE, MONTELLO NV"')
    ap.add_argument("--price", type=int, required=True)
    ap.add_argument("--fee", type=int, required=True)
    ap.add_argument("--monthly", type=int, required=True)
    ap.add_argument("--months", type=int, required=True)
    ap.add_argument("--example-bid", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    W, H = 1600, 1200
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    red = (178, 24, 24)
    ink = (20, 20, 20)
    grey = (90, 90, 90)

    d.rectangle([0, 0, W, 150], fill=red)
    lines = [
        (ImageFont.truetype(FONT_BOLD, 72), "white", "YOU ARE BIDDING ON THE DOWN PAYMENT", 38),
        (ImageFont.truetype(FONT_BOLD, 60), ink, a.lot, 210),
        (ImageFont.truetype(FONT, 50), ink, f"Price of the lot: {money(a.price)} (fixed, whatever the auction ends at)", 320),
        (ImageFont.truetype(FONT, 50), ink, f"Your winning bid comes off that {money(a.price)}", 395),
        (ImageFont.truetype(FONT, 50), ink, f"One-time document fee: {money(a.fee)}, added to your bid", 470),
        (ImageFont.truetype(FONT, 50), ink, f"Balance: about {money(a.monthly)} a month for {a.months} months", 545),
        (ImageFont.truetype(FONT_BOLD, 56), red, f"EXAMPLE: auction ends at {money(a.example_bid)}", 680),
        (ImageFont.truetype(FONT_BOLD, 56), ink, f"You pay {money(a.example_bid + a.fee)} now, then {money(a.monthly)}/month", 755),
        (ImageFont.truetype(FONT_BOLD, 50), red, "NOT A $1 LOT. PLEASE DO NOT BID IF THAT IS WHAT YOU WANT.", 900),
        (ImageFont.truetype(FONT, 40), grey, "No credit check. No prepayment penalty. Deed in your name at payoff.", 1010),
        (ImageFont.truetype(FONT, 36), grey, "Full terms in the description. Message us with questions before you bid.", 1090),
    ]
    for font, color, text, y in lines:
        w = d.textlength(text, font=font)
        while w > W - 80 and font.size > 24:
            font = ImageFont.truetype(font.path, font.size - 2)
            w = d.textlength(text, font=font)
        d.text(((W - w) / 2, y), text, font=font, fill=color)
    im.save(a.out, optimize=True)
    print(a.out)

if __name__ == "__main__":
    main()
