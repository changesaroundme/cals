// cam-relay: forwards requests for hosts that refuse GitHub's runners.
// Deployed by .github/workflows/relay.yml; see caltools/relay.py for the client.
//   GET/POST https://cam-relay.<acct>.workers.dev/<host>/<path>?<query>
//   header X-Relay-Key: <RELAY_KEY secret>
const ALLOWED_HOST = /^[a-z0-9-]+\.legistar\.com$/;
const PASS_HEADERS = ["content-type", "accept", "user-agent", "accept-language"];

export default {
  async fetch(request, env) {
    if (!env.RELAY_KEY || request.headers.get("x-relay-key") !== env.RELAY_KEY) {
      return new Response("forbidden", { status: 403 });
    }
    if (!["GET", "POST", "HEAD"].includes(request.method)) {
      return new Response("method not allowed", { status: 405 });
    }
    const url = new URL(request.url);
    const slash = url.pathname.indexOf("/", 1);
    const host = (slash < 0 ? url.pathname.slice(1) : url.pathname.slice(1, slash)).toLowerCase();
    if (!ALLOWED_HOST.test(host)) {
      return new Response("host not allowed", { status: 400 });
    }
    const path = slash < 0 ? "/" : url.pathname.slice(slash);
    const headers = new Headers();
    for (const h of PASS_HEADERS) {
      const v = request.headers.get(h);
      if (v) headers.set(h, v);
    }
    const upstream = await fetch(`https://${host}${path}${url.search}`, {
      method: request.method,
      headers,
      body: request.method === "POST" ? await request.arrayBuffer() : undefined,
      redirect: "follow",
    });
    const out = new Headers(upstream.headers);
    out.set("x-relay-upstream-status", String(upstream.status));
    return new Response(upstream.body, { status: upstream.status, headers: out });
  },
};
