import { createRemoteJWKSet, jwtVerify } from "jose";
import { canAccessRoute, parseRoleMap, roleForEmail } from "./authz.js";

let remoteJwks;

function corsHeaders(origin, env) {
  return {
    "Access-Control-Allow-Origin": origin || env.FRONTEND_ORIGIN,
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Accept, Content-Type",
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Max-Age": "600",
    "Vary": "Origin"
  };
}

async function verifyAccess(request, env) {
  if (!env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD) {
    throw new Error("Cloudflare Access authentication is not configured.");
  }
  const team = env.ACCESS_TEAM_DOMAIN.replace(/\/$/, "");
  const assertion = request.headers.get("Cf-Access-Jwt-Assertion");
  if (!assertion) throw new Error("Authentication required.");
  if (!remoteJwks) remoteJwks = createRemoteJWKSet(new URL(team + "/cdn-cgi/access/certs"));
  const verified = await jwtVerify(assertion, remoteJwks, {
    issuer: team,
    audience: env.ACCESS_AUD
  });
  const email = String(verified.payload.email || "").trim().toLowerCase();
  if (!email) throw new Error("The authenticated identity has no email claim.");
  const roleMap = parseRoleMap(env.ROLE_MAP);
  const role = roleForEmail(email, roleMap);
  if (!role) throw new Error("This identity has not been assigned a FieldInsight role.");
  return { email, role };
}

function json(data, status, origin, env) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(origin, env),
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff"
    }
  });
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    if (origin && origin !== env.FRONTEND_ORIGIN) {
      return new Response("Origin not allowed.", { status: 403, headers: { "Vary": "Origin" } });
    }
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(origin, env) });
    }

    const incoming = new URL(request.url);
    const path = incoming.pathname;
    if (!path.startsWith("/api/") && !path.startsWith("/reports/")) {
      return json({ ok: false, error: "Not found." }, 404, origin, env);
    }

    let identity;
    try {
      identity = await verifyAccess(request, env);
    } catch (error) {
      console.error(JSON.stringify({
        event: "identity_verification_failed",
        reason: error && error.message ? error.message : "unknown"
      }));
      return json({ ok: false, error: "Sign-in required or this account has not been provisioned." }, 401, origin, env);
    }

    if (path === "/api/field/submissions" || path.startsWith("/api/field/submissions/")) {
      return json({
        ok: false,
        code: "FIELD_COLLECTION_DISABLED",
        error: "Field submissions are disabled until the approved collection service and privacy controls are deployed."
      }, 423, origin, env);
    }

    if (!canAccessRoute(identity.role, request.method, path)) {
      return json({ ok: false, code: "FORBIDDEN", error: "Your FieldInsight role does not permit this action." }, 403, origin, env);
    }

    if (path === "/api/session") {
      return json({
        ok: true,
        identity: { email: identity.email, role: identity.role },
        permissions: {
          assetsRead: identity.role === "admin" || identity.role === "asset_manager",
          assetsWrite: identity.role === "admin" || identity.role === "asset_manager",
          researchRead: identity.role === "admin" || identity.role === "research_assistant",
          fieldFormsPreview: ["admin", "field_officer", "research_assistant"].includes(identity.role),
          fieldSubmissionsEnabled: false
        }
      }, 200, origin, env);
    }

    // Identity and role checks are live; all data adapters remain deliberately disconnected.
    return json({
      ok: false,
      code: "SERVICE_NOT_CONNECTED",
      error: "Identity verified. This data service is not connected or enabled."
    }, 503, origin, env);
  }
};
