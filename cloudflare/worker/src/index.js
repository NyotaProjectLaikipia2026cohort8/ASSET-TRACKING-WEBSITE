import { createRemoteJWKSet, jwtVerify } from "jose";

let remoteJwks;

function corsHeaders(origin, env) {
  return {
    "Access-Control-Allow-Origin": origin || env.FRONTEND_ORIGIN,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Max-Age": "600",
    "Vary": "Origin"
  };
}

async function verifyAccess(request, env) {
  if (!env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD || !env.API_TOKEN) {
    throw new Error("Worker authentication configuration is incomplete.");
  }
  const team = env.ACCESS_TEAM_DOMAIN.replace(/\/$/, "");
  const assertion = request.headers.get("Cf-Access-Jwt-Assertion");
  if (!assertion) throw new Error("Authentication required.");
  if (!remoteJwks) remoteJwks = createRemoteJWKSet(
    new URL(team + "/cdn-cgi/access/certs")
  );
  const verified = await jwtVerify(assertion, remoteJwks, {
    issuer: team,
    audience: env.ACCESS_AUD
  });
  const email = String(verified.payload.email || "").toLowerCase();
  const allowed = (env.ALLOWED_EMAILS || "").split(",")
    .map(value => value.trim().toLowerCase()).filter(Boolean);
  if (allowed.length && !allowed.includes(email)) {
    throw new Error("This account is not authorised for FieldInsight.");
  }
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (origin && origin !== env.FRONTEND_ORIGIN) {
      return new Response("Origin not allowed.", { status: 403 });
    }
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(origin, env) });
    }
    const incoming = new URL(request.url);
    if (!incoming.pathname.startsWith("/api/") &&
        !incoming.pathname.startsWith("/reports/") &&
        incoming.pathname !== "/health") {
      return new Response("Not found.", { status: 404 });
    }
    try {
      await verifyAccess(request, env);
    } catch (error) {
      console.error(JSON.stringify({ event: "access_verification_failed", name: error && error.name ? error.name : "Error" }));
      return new Response(JSON.stringify({
        ok: false, error: "Authentication required."
      }), {
        status: 401,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          ...corsHeaders(origin, env),
          "Cache-Control": "no-store"
        }
      });
    }

    if (!env.API_ORIGIN || !env.API_TOKEN) {
      return new Response(JSON.stringify({
        ok: false, error: "The secure research service is not configured."
      }), {
        status: 503,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          ...corsHeaders(origin, env),
          "Cache-Control": "no-store"
        }
      });
    }

    try {
      const upstream = new URL(incoming.pathname + incoming.search, env.API_ORIGIN);
      const headers = new Headers(request.headers);
      headers.delete("Cf-Access-Jwt-Assertion");
      headers.delete("Cookie");
      headers.set("Authorization", "Bearer " + env.API_TOKEN);
      headers.delete("Host");
      const upstreamRequest = new Request(upstream.toString(), {
        method: request.method,
        headers,
        body: ["GET", "HEAD"].includes(request.method) ? undefined : request.body,
        redirect: "manual"
      });
      const response = await fetch(upstreamRequest);
      const outputHeaders = new Headers(response.headers);
      for (const [key, value] of Object.entries(corsHeaders(origin, env))) {
        outputHeaders.set(key, value);
      }
      outputHeaders.set("Cache-Control", "no-store");
      outputHeaders.delete("Set-Cookie");
      return new Response(response.body, {
        status: response.status, statusText: response.statusText, headers: outputHeaders
      });
    } catch (error) {
      console.error(JSON.stringify({ event: "research_upstream_failed", name: error && error.name ? error.name : "Error" }));
      return new Response(JSON.stringify({
        ok: false, error: "The secure research service is unavailable."
      }), {
        status: 503,
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          ...corsHeaders(origin, env),
          "Cache-Control": "no-store"
        }
      });
    }
  }
};
