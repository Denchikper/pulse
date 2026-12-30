import assert from "node:assert/strict";
import { test } from "node:test";
import { preview } from "vite";

test("the production SPA serves deep links and its entry bundle", async () => {
  const app = await preview({ preview: { host: "127.0.0.1", port: 0 } });
  try {
    const { port } = app.httpServer.address();
    const base = `http://127.0.0.1:${port}`;
    for (const route of ["/", "/ru/controllers", "/en/settings", "/en/controllers/123"]) {
      const response = await fetch(`${base}${route}`);
      assert.equal(response.status, 200);
      const html = await response.text();
      assert.match(html, /id="root"/);
      const script = html.match(/<script[^>]+src="([^"]+)"/)?.[1];
      assert.ok(script);
      assert.equal((await fetch(new URL(script, base))).status, 200);
    }
  } finally {
    await app.close();
  }
});
