import { NextResponse } from 'next/server';
import {
  getPurchase,
  getPurchases,
  isOrderId,
  LotNotFoundError,
  PurchaseNotConfirmedError,
  recordPurchase,
} from '@/lib/buywander-purchases';
import { isRecord } from '@/lib/buywander';

export const dynamic = 'force-dynamic';

/** Dashboard-facing: every purchase newest first, or one by ?auction_id=. */
export async function GET(request: Request) {
  const auctionId = new URL(request.url).searchParams.get('auction_id');
  if (auctionId) {
    const one = await getPurchase(auctionId);
    return NextResponse.json({ purchases: one ? [one] : [] });
  }
  return NextResponse.json({ purchases: await getPurchases() });
}

/**
 * Mark a lot as bought. Body { auction_id, run_id?, paid_usd?, notes?,
 * order_id?, confirmed? }. A new record needs a BuyWander order id or
 * confirmed: true (the operator's own Bought click); anything else is 400,
 * so no script can mark a lot won on an assumption.
 * 201 with the new record, 200 with the existing one when already recorded,
 * 404 when no stored run holds the auction id.
 */
export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: 'Invalid JSON body' }, { status: 400 });
  }
  if (!isRecord(body) || typeof body.auction_id !== 'string' || !body.auction_id.trim()) {
    return NextResponse.json({ error: 'auction_id is required' }, { status: 400 });
  }
  if (body.paid_usd !== undefined && body.paid_usd !== null && typeof body.paid_usd !== 'number') {
    return NextResponse.json({ error: 'paid_usd must be a number or null' }, { status: 400 });
  }
  if (body.order_id !== undefined && body.order_id !== null && !isOrderId(body.order_id)) {
    return NextResponse.json({ error: 'order_id must be a BuyWander order id (8-4-4-4-12 hex)' }, { status: 400 });
  }
  const auctionId = body.auction_id.trim();
  const existing = await getPurchase(auctionId);
  if (existing) return NextResponse.json({ purchase: existing }, { status: 200 });
  try {
    const purchase = await recordPurchase({
      auction_id: auctionId,
      run_id: typeof body.run_id === 'string' ? body.run_id : undefined,
      paid_usd: typeof body.paid_usd === 'number' ? body.paid_usd : null,
      notes: typeof body.notes === 'string' ? body.notes : undefined,
      order_id: typeof body.order_id === 'string' ? body.order_id : null,
      confirmed: body.confirmed === true,
    });
    return NextResponse.json({ purchase }, { status: 201 });
  } catch (err) {
    if (err instanceof LotNotFoundError) {
      return NextResponse.json({ error: err.message }, { status: 404 });
    }
    if (err instanceof PurchaseNotConfirmedError) {
      return NextResponse.json({ error: err.message }, { status: 400 });
    }
    throw err;
  }
}
