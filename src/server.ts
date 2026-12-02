import "dotenv/config";
import { app } from "./app";
import { createAccessToken, refreshTokenExpiresAt } from "./security/tokens";

const port = Number(process.env.PORT ?? "3000");
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error("PORT must be a whole number from 1 to 65535");
}

const databaseUrl = process.env.DATABASE_URL;
if (!databaseUrl) {
  throw new Error("DATABASE_URL must be set before the server can start");
}
let databaseProtocol: string;
try {
  databaseProtocol = new URL(databaseUrl).protocol;
} catch {
  throw new Error("DATABASE_URL must be a valid PostgreSQL connection URL");
}
if (databaseProtocol !== "postgres:" && databaseProtocol !== "postgresql:") {
  throw new Error("DATABASE_URL must use the postgres or postgresql protocol");
}

if (process.env.DATABASE_SSL !== undefined && !["true", "false"].includes(process.env.DATABASE_SSL)) {
  throw new Error("DATABASE_SSL must be true or false");
}
createAccessToken({ sub: "startup-validation", email: "startup@example.invalid" });
refreshTokenExpiresAt();

app.listen(port, () => {
  console.log("Authentication API listening on port " + port);
});
