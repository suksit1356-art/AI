import express from "express";
import cors from "cors";
import helmet from "helmet";
import { databasePool } from "./db";
import { authRouter } from "./routes/auth";

export const app = express();

const trustProxyHops = Number(process.env.TRUST_PROXY_HOPS ?? "0");
if (!Number.isInteger(trustProxyHops) || trustProxyHops < 0 || trustProxyHops > 10) {
  throw new Error("TRUST_PROXY_HOPS must be a whole number from 0 to 10");
}
app.set("trust proxy", trustProxyHops);

app.use(helmet());
app.use(cors());
app.use(express.json({ limit: "10kb" }));

app.get("/health", async (_req, res) => {
  try {
    await databasePool().query("SELECT 1");
    res.status(200).json({ status: "ok", service: "ai-auth-api", database: "ok" });
  } catch {
    res.status(503).json({ status: "unavailable", service: "ai-auth-api", database: "unavailable" });
  }
});

app.use("/api/auth", authRouter);

app.use((_req, res) => {
  res.status(404).json({ error: "Route not found" });
});

app.use((err: unknown, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
});
