import "dotenv/config";
import assert from "node:assert/strict";
import { once } from "node:events";
import { randomUUID } from "node:crypto";
import { after, before, describe, it } from "node:test";
import type { Server } from "node:http";
import { app } from "../src/app";
import { databasePool } from "../src/db";

let server: Server;
let baseUrl = "";
const testEmails: string[] = [];

async function post(path: string, body: unknown): Promise<Response> {
  return fetch(baseUrl + path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body)
  });
}

async function registerAccount(): Promise<{ email: string; password: string }> {
  const email = "test-" + randomUUID() + "@example.com";
  const password = "correct-horse-battery";
  testEmails.push(email);
  const response = await post("/api/auth/register", { email, password });
  assert.equal(response.status, 201);
  return { email, password };
}

async function loginAccount(email: string, password: string): Promise<{ accessToken: string; refreshToken: string }> {
  const response = await post("/api/auth/login", { email, password });
  assert.equal(response.status, 200);
  const body = await response.json() as { accessToken: string; refreshToken: string };
  assert.ok(body.accessToken);
  assert.ok(body.refreshToken);
  return body;
}

describe("authentication API backed by PostgreSQL", () => {
  before(async () => {
    server = app.listen(0);
    await once(server, "listening");
    const address = server.address();
    assert.ok(address && typeof address !== "string");
    baseUrl = "http://127.0.0.1:" + address.port;
  });

  after(async () => {
    if (server?.listening) {
      await new Promise<void>((resolve, reject) => {
        server.close((error) => error ? reject(error) : resolve());
      });
    }
    try {
      if (testEmails.length > 0) {
        await databasePool().query("DELETE FROM users WHERE email = ANY($1::varchar[])", [testEmails]);
      }
    } finally {
      await databasePool().end();
    }
  });

  it("reports a healthy API and database", async () => {
    const response = await fetch(baseUrl + "/health");
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      status: "ok",
      service: "ai-auth-api",
      database: "ok"
    });
  });

  it("registers an account and rejects duplicate email addresses", async () => {
    const account = await registerAccount();
    const duplicate = await post("/api/auth/register", account);
    assert.equal(duplicate.status, 409);
  });

  it("rejects passwords that do not meet the minimum length", async () => {
    const response = await post("/api/auth/register", {
      email: "short-password-" + randomUUID() + "@example.com",
      password: "short"
    });
    assert.equal(response.status, 400);
  });

  it("issues tokens for valid credentials and rejects invalid credentials", async () => {
    const account = await registerAccount();
    const tokens = await loginAccount(account.email, account.password);
    assert.ok(tokens.accessToken);

    const invalid = await post("/api/auth/login", {
      email: account.email,
      password: "incorrect-password"
    });
    assert.equal(invalid.status, 401);
  });

  it("protects the current-user endpoint with a valid access token", async () => {
    const account = await registerAccount();
    const tokens = await loginAccount(account.email, account.password);

    const missingToken = await fetch(baseUrl + "/api/auth/me");
    assert.equal(missingToken.status, 401);

    const authorized = await fetch(baseUrl + "/api/auth/me", {
      headers: { authorization: "Bearer " + tokens.accessToken }
    });
    assert.equal(authorized.status, 200);
    const body = await authorized.json() as { user: { email: string } };
    assert.equal(body.user.email, account.email);
  });

  it("rotates refresh tokens and revokes them on logout", async () => {
    const account = await registerAccount();
    const tokens = await loginAccount(account.email, account.password);

    const rotated = await post("/api/auth/refresh", { refreshToken: tokens.refreshToken });
    assert.equal(rotated.status, 200);
    const newTokens = await rotated.json() as { accessToken: string; refreshToken: string };
    assert.ok(newTokens.accessToken);
    assert.ok(newTokens.refreshToken);

    const reusedOldToken = await post("/api/auth/refresh", { refreshToken: tokens.refreshToken });
    assert.equal(reusedOldToken.status, 401);

    const logout = await post("/api/auth/logout", { refreshToken: newTokens.refreshToken });
    assert.equal(logout.status, 204);

    const reusedLoggedOutToken = await post("/api/auth/refresh", { refreshToken: newTokens.refreshToken });
    assert.equal(reusedLoggedOutToken.status, 401);
  });
});
