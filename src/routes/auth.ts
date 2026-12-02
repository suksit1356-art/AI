import { randomUUID } from "node:crypto";
import { Router } from "express";
import { rateLimit } from "express-rate-limit";
import type { PoolClient } from "pg";
import bcrypt from "bcryptjs";
import { z } from "zod";
import { databasePool } from "../db";
import { authenticate } from "../middleware/authenticate";
import {
  createAccessToken,
  createRefreshToken,
  hashRefreshToken,
  refreshTokenExpiresAt
} from "../security/tokens";

export const authRouter = Router();

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Too many authentication requests; try again later" }
});
authRouter.use(authLimiter);

const registerSchema = z.object({
  email: z.string().email().max(254).transform((value) => value.trim().toLowerCase()),
  password: z.string().min(12).max(128)
});

const loginSchema = z.object({
  email: z.string().email().max(254).transform((value) => value.trim().toLowerCase()),
  password: z.string().min(1).max(128)
});

const refreshSchema = z.object({ refreshToken: z.string().min(1).max(256) });
type UserRow = { id: string; email: string; password_hash: string };

authRouter.post("/register", async (req, res, next) => {
  const parsed = registerSchema.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid input", details: parsed.error.flatten() });
    return;
  }

  try {
    const { email, password } = parsed.data;
    const passwordHash = await bcrypt.hash(password, 12);
    const userId = randomUUID();
    await databasePool().query(
      "INSERT INTO users (id, email, password_hash) VALUES ($1, $2, $3)",
      [userId, email, passwordHash]
    );
    res.status(201).json({ message: "Account created", user: { id: userId, email } });
  } catch (error) {
    if (typeof error === "object" && error !== null && "code" in error && error.code === "23505") {
      res.status(409).json({ error: "Email is already registered" });
      return;
    }
    next(error);
  }
});

authRouter.post("/login", async (req, res, next) => {
  const parsed = loginSchema.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid email or password" });
    return;
  }

  try {
    const { email, password } = parsed.data;
    const result = await databasePool().query<UserRow>(
      "SELECT id, email, password_hash FROM users WHERE email = $1",
      [email]
    );
    const user = result.rows[0];
    if (!user || !(await bcrypt.compare(password, user.password_hash))) {
      res.status(401).json({ error: "Invalid email or password" });
      return;
    }

    const accessToken = createAccessToken({ sub: user.id, email: user.email });
    const refreshToken = createRefreshToken();
    const refreshExpiry = refreshTokenExpiresAt();
    await databasePool().query(
      "INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at) VALUES ($1, $2, $3, $4)",
      [randomUUID(), user.id, hashRefreshToken(refreshToken), refreshExpiry]
    );

    res.status(200).json({
      message: "Login successful",
      accessToken,
      tokenType: "Bearer",
      expiresIn: process.env.JWT_ACCESS_EXPIRES_IN ?? "15m",
      refreshToken,
      refreshTokenExpiresAt: refreshExpiry.toISOString(),
      user: { id: user.id, email: user.email }
    });
  } catch (error) {
    next(error);
  }
});

authRouter.post("/refresh", async (req, res, next) => {
  const parsed = refreshSchema.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid refresh token" });
    return;
  }

  let client: PoolClient | undefined;
  let transactionOpen = false;
  try {
    client = await databasePool().connect();
    await client.query("BEGIN");
    transactionOpen = true;
    const oldToken = await client.query<{ user_id: string }>(
      "UPDATE refresh_tokens SET revoked_at = NOW() WHERE token_hash = $1 AND revoked_at IS NULL AND expires_at > NOW() RETURNING user_id",
      [hashRefreshToken(parsed.data.refreshToken)]
    );

    if (!oldToken.rows[0]) {
      await client.query("ROLLBACK");
      transactionOpen = false;
      res.status(401).json({ error: "Invalid or expired refresh token" });
      return;
    }

    const userResult = await client.query<{ id: string; email: string }>(
      "SELECT id, email FROM users WHERE id = $1",
      [oldToken.rows[0].user_id]
    );
    const user = userResult.rows[0];
    if (!user) {
      await client.query("ROLLBACK");
      transactionOpen = false;
      res.status(401).json({ error: "Invalid or expired refresh token" });
      return;
    }

    const accessToken = createAccessToken({ sub: user.id, email: user.email });
    const newRefreshToken = createRefreshToken();
    const newRefreshTokenExpiresAt = refreshTokenExpiresAt();
    await client.query(
      "INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at) VALUES ($1, $2, $3, $4)",
      [randomUUID(), user.id, hashRefreshToken(newRefreshToken), newRefreshTokenExpiresAt]
    );
    await client.query("COMMIT");
    transactionOpen = false;

    res.status(200).json({
      accessToken,
      tokenType: "Bearer",
      expiresIn: process.env.JWT_ACCESS_EXPIRES_IN ?? "15m",
      refreshToken: newRefreshToken,
      refreshTokenExpiresAt: newRefreshTokenExpiresAt.toISOString()
    });
  } catch (error) {
    if (transactionOpen && client) {
      await client.query("ROLLBACK").catch(() => undefined);
    }
    next(error);
  } finally {
    client?.release();
  }
});

authRouter.post("/logout", async (req, res, next) => {
  const parsed = refreshSchema.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid refresh token" });
    return;
  }

  try {
    await databasePool().query(
      "UPDATE refresh_tokens SET revoked_at = NOW() WHERE token_hash = $1 AND revoked_at IS NULL",
      [hashRefreshToken(parsed.data.refreshToken)]
    );
    res.status(204).end();
  } catch (error) {
    next(error);
  }
});

authRouter.get("/me", authenticate, async (req, res, next) => {
  try {
    const result = await databasePool().query<{ id: string; email: string }>(
      "SELECT id, email FROM users WHERE id = $1",
      [req.authUser?.id]
    );
    const user = result.rows[0];
    if (!user) {
      res.status(401).json({ error: "Account no longer exists" });
      return;
    }
    res.status(200).json({ user });
  } catch (error) {
    next(error);
  }
});
