import { createHash, randomBytes } from "node:crypto";
import jwt from "jsonwebtoken";

export type AccessClaims = { sub: string; email: string };

export function accessSecret(): string {
  const secret = process.env.JWT_ACCESS_SECRET;
  if (!secret || secret.length < 32) {
    throw new Error("JWT_ACCESS_SECRET must be set and contain at least 32 characters");
  }
  return secret;
}

export function createAccessToken(user: AccessClaims): string {
  const expiresIn = (process.env.JWT_ACCESS_EXPIRES_IN ?? "15m") as jwt.SignOptions["expiresIn"];
  return jwt.sign({ email: user.email }, accessSecret(), {
    subject: user.sub,
    expiresIn
  });
}

export function createRefreshToken(): string {
  return randomBytes(32).toString("base64url");
}

export function hashRefreshToken(token: string): string {
  return createHash("sha256").update(token).digest("hex");
}

export function refreshTokenExpiresAt(now = Date.now()): Date {
  const rawDays = process.env.JWT_REFRESH_TTL_DAYS ?? "30";
  const days = Number(rawDays);
  if (!Number.isInteger(days) || days < 1 || days > 365) {
    throw new Error("JWT_REFRESH_TTL_DAYS must be a whole number from 1 to 365");
  }
  return new Date(now + days * 24 * 60 * 60 * 1000);
}
