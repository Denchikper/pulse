import assert from "node:assert/strict";
import { test } from "node:test";

const base = process.env.PULSE_WEB_URL ?? "http://localhost:3000";

test("the root selects Russian", async () => {
  const response = await fetch(base, { redirect: "manual" });
  assert.match(response.headers.get("location") ?? "", /\/ru$/);
});

for (const [locale, title] of [
  ["ru", "Вход в Пульс"],
  ["en", "Sign in to Pulse"],
]) {
  test(`controller route renders in ${locale} with the standalone sign-in form`, async () => {
    const response = await fetch(`${base}/${locale}/controllers`);
    assert.equal(response.status, 200);
    const html = await response.text();
    assert.match(html, new RegExp(`<html[^>]+lang="${locale}"`));
    assert.match(html, new RegExp(`<h1[^>]*>${title}</h1>`));
    assert.match(html, /autocomplete="current-password"/i);
    assert.doesNotMatch(html, /pulse_admin_session/);
    assert.match(html, /class="signal-auth"/);
  });
}

test("language selector is in settings", async () => {
  const response = await fetch(`${base}/ru/settings`);
  assert.equal(response.status, 200);
  const html = await response.text();
  assert.match(html, /<select[^>]+id="interface-language"/);
  assert.match(html, /<option[^>]+value="en"/);
});

test("overview links to the controller section", async () => {
  const response = await fetch(`${base}/en`);
  assert.equal(response.status, 200);
  const html = await response.text();
  assert.match(html, /<h1[^>]*>Overview<\/h1>/);
  assert.match(html, /href="\/en\/controllers"/);
});

test("an unknown route returns 404", async () => {
  const response = await fetch(`${base}/en/unknown`);
  assert.equal(response.status, 404);
});
