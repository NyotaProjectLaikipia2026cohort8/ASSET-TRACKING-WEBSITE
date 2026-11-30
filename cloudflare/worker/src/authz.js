export const ROLE_PERMISSIONS = Object.freeze({
  admin: ["assets:read", "assets:write", "research:read", "research:write", "forms:preview", "finance:read", "users:manage"],
  asset_manager: ["assets:read", "assets:write"],
  field_officer: ["forms:preview"],
  research_assistant: ["forms:preview", "research:read"],
  finance: ["finance:read"],
  viewer: ["public:read"]
});

export function parseRoleMap(raw) {
  if (!raw) throw new Error("ROLE_MAP is not configured.");
  let input;
  try { input = JSON.parse(raw); } catch { throw new Error("ROLE_MAP must be valid JSON."); }
  if (!input || Array.isArray(input) || typeof input !== "object") {
    throw new Error("ROLE_MAP must be a JSON object keyed by email address.");
  }
  const output = Object.create(null);
  for (const [email, roleValue] of Object.entries(input)) {
    const key = String(email).trim().toLowerCase();
    const role = String(roleValue).trim().toLowerCase();
    if (!key || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(key)) {
      throw new Error("ROLE_MAP contains an invalid email address.");
    }
    if (Object.hasOwn(output, key)) throw new Error("ROLE_MAP contains duplicate email addresses after normalisation.");
    if (!Object.hasOwn(ROLE_PERMISSIONS, role)) {
      throw new Error("ROLE_MAP contains an unsupported role.");
    }
    output[key] = role;
  }
  return output;
}

export function roleForEmail(email, roleMap) {
  if (!email || !roleMap) return null;
  return roleMap[String(email).trim().toLowerCase()] || null;
}

export function hasPermission(role, permission) {
  if (!role || !ROLE_PERMISSIONS[role]) return false;
  return ROLE_PERMISSIONS[role].includes(permission);
}

export function routePermission(method, pathname) {
  const verb = String(method || "GET").toUpperCase();
  if (pathname === "/api/session" && verb === "GET") return "session:read";
  if (pathname === "/api/field/catalog" && verb === "GET") return "forms:preview";
  if (pathname === "/api/assets" && verb === "GET") return "assets:read";
  if (pathname === "/api/assets" && ["POST", "PUT", "PATCH", "DELETE"].includes(verb)) return "assets:write";
  if ((pathname === "/api/research/library" || pathname.startsWith("/reports/")) && verb === "GET") return "research:read";
  if (pathname.startsWith("/api/finance/") && verb === "GET") return "finance:read";
  return null;
}

export function canAccessRoute(role, method, pathname) {
  if (pathname === "/api/session" && String(method).toUpperCase() === "GET") {
    return Boolean(role && ROLE_PERMISSIONS[role]);
  }
  const permission = routePermission(method, pathname);
  return Boolean(permission && hasPermission(role, permission));
}
