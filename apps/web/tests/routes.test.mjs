import assert from "node:assert/strict";
import { test } from "node:test";

const base = process.env.PULSE_WEB_URL ?? "http://localhost:3000";

test("the root selects Russian", async () => {
  const response = await fetch(base, { redirect: "manual" });
  assert.match(response.headers.get("location") ?? "", /\/ru$/);
});

for (const [locale, other, title] of [
  ["ru", "en", "Контроллеры"],
  ["en", "ru", "Controllers"],
]) {
  test(`controller route renders in ${locale} and links to the same page in ${other}`, async () => {
    const response = await fetch(`${base}/${locale}/controllers`);
    assert.equal(response.status, 200);
    const html = await response.text();
    assert.match(html, new RegExp(`<html[^>]+lang="${locale}"`));
    assert.match(html, new RegExp(`<h1[^>]*>${title}</h1>`));
    assert.match(html, /autocomplete="current-password"/i);
    assert.doesNotMatch(html, /pulse_admin_session/);
    const alternate = `/${other}/controllers`;
    assert.ok(html.includes(`href="${alternate}"`));
    const switched = await fetch(new URL(alternate, base));
    assert.equal(switched.status, 200);
    assert.match(await switched.text(), new RegExp(`<html[^>]+lang="${other}"`));
  });
}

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
