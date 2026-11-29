import test from "node:test";
import assert from "node:assert/strict";
import { canAccessRoute, hasPermission, parseRoleMap, roleForEmail } from "../src/authz.js";

const roleMap = parseRoleMap(JSON.stringify({
  "admin@example.test": "admin",
  "field.officer@example.test": "field_officer",
  "research.assistant@example.test": "research_assistant"
}));

test("three distinct test identities resolve to their assigned roles", () => {
  assert.equal(roleForEmail("ADMIN@example.test", roleMap), "admin");
  assert.equal(roleForEmail("field.officer@example.test", roleMap), "field_officer");
  assert.equal(roleForEmail("research.assistant@example.test", roleMap), "research_assistant");
});

test("unknown identities fail closed", () => {
  assert.equal(roleForEmail("unlisted@example.test", roleMap), null);
  assert.equal(hasPermission(null, "assets:read"), false);
});

test("administrator has the expected elevated permissions", () => {
  for (const permission of ["assets:read", "assets:write", "research:read", "research:write", "forms:preview", "finance:read", "users:manage"]) {
    assert.equal(hasPermission("admin", permission), true, permission);
  }
});

test("field officer can preview forms but cannot access asset or research records", () => {
  assert.equal(canAccessRoute("field_officer", "GET", "/api/field/catalog"), true);
  assert.equal(canAccessRoute("field_officer", "GET", "/api/assets"), false);
  assert.equal(canAccessRoute("field_officer", "GET", "/api/research/library"), false);
});

test("research assistant can read research but cannot access asset records or write", () => {
  assert.equal(canAccessRoute("research_assistant", "GET", "/api/research/library"), true);
  assert.equal(canAccessRoute("research_assistant", "GET", "/reports/brief-123"), true);
  assert.equal(canAccessRoute("research_assistant", "GET", "/api/assets"), false);
  assert.equal(canAccessRoute("research_assistant", "POST", "/api/assets"), false);
});

test("only administrator and asset manager can write asset records", () => {
  assert.equal(canAccessRoute("admin", "POST", "/api/assets"), true);
  assert.equal(canAccessRoute("asset_manager", "PATCH", "/api/assets"), true);
  assert.equal(canAccessRoute("field_officer", "POST", "/api/assets"), false);
  assert.equal(canAccessRoute("research_assistant", "DELETE", "/api/assets"), false);
});

test("field submissions are not granted by any role in the current route policy", () => {
  for (const role of ["admin", "asset_manager", "field_officer", "research_assistant", "finance", "viewer"]) {
    assert.equal(canAccessRoute(role, "POST", "/api/field/submissions"), false);
  }
});

test("malformed and unsupported role maps are rejected", () => {
  assert.throws(() => parseRoleMap("{"), /valid JSON/);
  assert.throws(() => parseRoleMap(JSON.stringify({ "bad@example.test": "superuser" })), /unsupported role/);
  assert.throws(() => parseRoleMap(JSON.stringify({ "A@example.test": "admin", "a@example.test": "field_officer" })), /duplicate email/);
  assert.throws(() => parseRoleMap(""), /not configured/);
});
