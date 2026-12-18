// worker-llm-gateway.js - Cloudflare Worker: endpoint OpenAI-compatible
// POST /v1/chat/completions -> Cloudflare Workers AI REST.
// Sin tarjeta: Workers AI free (10k Neuronas/dia, 100k req/dia).
// Secrets (npx wrangler secret put): CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN
// (token con scope Workers AI + Workers:Write).
//
// Modelos sugeridos (Workers AI): @hf/meta-llama/Llama-3.3-70B-Instruct,
// @nvidia/Llama-3.3-Nemotron-Super-49B-v1.5, @qwen/qwen3-30b-a3b-instruct-2507
const AI = "https://api.cloudflare.com/client/v4/accounts/{ACCT}/ai/run/{MODEL}";

export default {
  async fetch(request, env) {
    const cors = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type, Authorization",
    };
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });

    if (request.method === "GET" && new URL(request.url).pathname === "/v1/models") {
      return Response.json({
        object: "list",
        data: [
          { id: "workers-ai/@hf/meta-llama/Llama-3.3-70B-Instruct", object: "model" },
          { id: "workers-ai/@nvidia/Llama-3.3-Nemotron-Super-49B-v1.5", object: "model" },
          { id: "workers-ai/@qwen/qwen3-30b-a3b-instruct-2507", object: "model" },
        ],
      }, { headers: cors });
    }

    if request.method === "POST" && new URL(request.url).pathname === "/v1/chat/completions") {
      // Autenticacion: si se define el secreto GATEWAY_TOKEN, se exige Bearer.
      // Asi los GitHub Actions / agentes remotos solo usan el worker con token.
      const auth = request.headers.get("Authorization", "");
      if (env.GATEWAY_TOKEN && auth !== "Bearer " + env.GATEWAY_TOKEN) {
        return json(401, { error: "no autorizado" }, cors);
      }
      let body;
      try { body = await request.json(); } catch { return json(400, { error: "json invalido" }, cors); }
      const modelo = body.model || "workers-ai/@hf/meta-llama/Llama-3.3-70B-Instruct";
      const pref = "workers-ai/";
      const short = modelo.startsWith(pref) ? modelo.slice(pref.length) : modelo;
      const url = AI.replace("{ACCT}", env.CLOUDFLARE_ACCOUNT_ID).replace("{MODEL}", encodeURIComponent(short));
      const up = await fetch(url, {
        method: "POST",
        headers: {
          "Authorization": "Bearer " + env.CLOUDFLARE_API_TOKEN,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ ...body, model: undefined, max_tokens: body.max_tokens || 512 }),
      }).then(async r => ({ status: r.status, json: await r.json() }))
        .catch(e => ({ status: 502, json: { error: String(e) } }));

      if (up.status !== 200 || !up.json.success) {
        return json(up.status, { error: { message: JSON.stringify(up.json.errors || up.json).slice(0, 400) } }, cors);
      }
      const res = up.json.result || {};
      const contenido = typeof res === "string" ? res : (res.response || JSON.stringify(res).slice(0, 4000));
      return json(200, {
        id: "gw-" + Date.now(),
        object: "chat.completion",
        model: modelo,
        choices: [{ index: 0, message: { role: "assistant", content: contenido }, finish_reason: "stop" }],
        usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 },
      }, cors);
    }

    return json(404, { error: "not found" }, cors);
  },
};

function json(code, obj, cors) {
  return new Response(JSON.stringify(obj), {
    status: code,
    headers: { ...cors, "Content-Type": "application/json; charset=utf-8" },
  });
}
