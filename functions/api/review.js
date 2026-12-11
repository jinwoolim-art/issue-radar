// 삐빅 발행 전 검토 — 승인/수정요청/소재선택 결과 저장 (Cloudflare Pages Functions + KV)
// 사이트 자체가 Cloudflare Access(팀원 이메일만)로 보호됨. 키: d:<kind>:<id>
const KINDS = ["video", "topic"];
const STATUS = { video: ["pending", "revise", "approved"], topic: ["cand", "chosen", "skip"] };

export async function onRequestGet({ env }) {
  const out = {};
  let cursor;
  do {
    const r = await env.bbibik_review.list({ prefix: "d:", cursor });
    for (const k of r.keys) {
      const v = await env.bbibik_review.get(k.name, "json");
      if (v) out[k.name.slice(2)] = v;
    }
    cursor = r.list_complete ? undefined : r.cursor;
  } while (cursor);
  return Response.json(out, { headers: { "cache-control": "no-store" } });
}

export async function onRequestPost({ request, env }) {
  let b;
  try { b = await request.json(); } catch { return new Response("bad json", { status: 400 }); }
  const { kind, id, status } = b;
  if (!KINDS.includes(kind) || !/^[A-Za-z0-9_.-]{1,80}$/.test(id || "") || !STATUS[kind].includes(status)) {
    return new Response("bad request", { status: 400 });
  }
  const val = {
    status,
    note: String(b.note || "").slice(0, 1000),
    at: Date.now(),
    by: request.headers.get("cf-access-authenticated-user-email") || "",
  };
  await env.bbibik_review.put(`d:${kind}:${id}`, JSON.stringify(val));
  return Response.json({ ok: true, ...val });
}
