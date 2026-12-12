import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { webcrypto } from "node:crypto";
import vm from "node:vm";
import test from "node:test";

const source = readFileSync(new URL("../src/push.js", import.meta.url), "utf8")
  .replace(/^import\s*\{[\s\S]*?\}\s*from\s*"\.\/api.js";/, "")
  .replace(/^export \{.*\};/gm, "")
  .replaceAll("export ", "");

async function fixture(invalid) {
  let unsubscribed = 0;
  let created = 0;
  let subscribed = 0;
  const endpoint = "https://push.example.test/old";
  const hash = Buffer.from(await webcrypto.subtle.digest("SHA-256", new TextEncoder().encode(endpoint))).toString("hex");
  const old = { endpoint, unsubscribe: async () => { unsubscribed++; }, toJSON: () => ({ endpoint, keys: { p256dh: "key", auth: "key" } }) };
  const fresh = { endpoint: "https://push.example.test/new", toJSON: () => ({ endpoint: "https://push.example.test/new", keys: { p256dh: "new", auth: "new" } }) };
  const registration = { pushManager: { getSubscription: async () => old, subscribe: async () => { subscribed++; return fresh; } } };
  const config = { enabled: true, vapid_public_key: "AQIDBA", devices: [{ endpoint_hash: hash, enabled: invalid ? 0 : 1, invalidated_at: invalid ? "expired" : null }] };
  const context = vm.createContext({ crypto: webcrypto, TextEncoder, Uint8Array, Notification: { permission: "granted", requestPermission: async () => "granted" }, navigator: { userAgent: "iPhone", standalone: true, serviceWorker: { getRegistration: async () => registration } }, window: { PushManager: {}, Notification: {}, matchMedia: () => ({ matches: true }), atob }, getPushConfig: async () => config, createPushSubscription: async () => { created++; }, deletePushSubscription: async () => {}, testPushNotification: async () => {} });
  vm.runInContext(source+"\nglobalThis.api={enableBackgroundPush,currentDeviceState};", context);
  return { api: context.api, config, old, counts: () => ({ unsubscribed, created, subscribed }) };
}

test("an expired server subscription is replaced before re-enrollment", async () => {
  const f = await fixture(true);
  assert.equal((await f.api.currentDeviceState(f.config, f.old)).needsRenewal, true);
  await f.api.enableBackgroundPush();
  assert.deepEqual(f.counts(), { unsubscribed: 1, created: 1, subscribed: 1 });
});

test("a healthy device is retained and server readiness is authoritative", async () => {
  const f = await fixture(false);
  assert.equal((await f.api.currentDeviceState(f.config, f.old)).active, true);
  await f.api.enableBackgroundPush();
  assert.deepEqual(f.counts(), { unsubscribed: 0, created: 1, subscribed: 0 });
});
