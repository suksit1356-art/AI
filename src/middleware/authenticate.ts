import type { NextFunction, Request, Response } from "express";
import jwt from "jsonwebtoken";
import { accessSecret } from "../security/tokens";

declare global {
  namespace Express {
    interface Request {
      authUser?: { id: string; email: string };
    }
  }
}

export function authenticate(req: Request, res: Response, next: NextFunction): void {
  const header = req.header("authorization");
  const [scheme, token] = header?.split(" ") ?? [];

  if (scheme !== "Bearer" || !token) {
    res.status(401).json({ error: "Authentication required" });
    return;
  }

  try {
    const claims = jwt.verify(token, accessSecret());
    if (typeof claims === "string" || typeof claims.sub !== "string" || typeof claims.email !== "string") {
      res.status(401).json({ error: "Invalid access token" });
      return;
    }

    req.authUser = { id: claims.sub, email: claims.email };
    next();
  } catch {
    res.status(401).json({ error: "Invalid or expired access token" });
  }
}
