import { NextResponse } from 'next/server';
import { requireAgentToken } from '@/lib/agent-auth';
import { bidRuleFromEnv, scoreFind, screenFinds, sortFinds, validateAgentOutput, type BuywanderAgentOutput } from '@/lib/buywander';

export const dynamic = 'force-dynamic';

/**
 * Agent-facing (bearer AGENT_TOKEN): score and screen a scan output exactly
 * as POST /api/buywander/runs would, but store nothing and push nothing. The
 * scan script calls it between batches to count how many lots have been
 * approved so far, so it knows whether to look up more.
 */
export async function POST(request: Request) {
  const denied = requireAgentToken(request);
  if (denied) return denied;
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: 'Invalid JSON body' }, { status: 400 });
  }
  const problem = validateAgentOutput(body);
  if (problem) return NextResponse.json({ error: problem }, { status: 400 });
  const output = body as BuywanderAgentOutput;
  const rule = bidRuleFromEnv();
  const screened = screenFinds(sortFinds(output.finds.map(f => scoreFind(f, rule))), output.skipped ?? [], rule);
  return NextResponse.json({
    approved: screened.finds.map(f => ({ auction_id: f.auction_id, source: f.source ?? null })),
    rejected: screened.skipped.length - (output.skipped ?? []).length,
  });
}
