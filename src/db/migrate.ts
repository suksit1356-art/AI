import "dotenv/config";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { databasePool } from "../db";

async function migrate(): Promise<void> {
  const sql = await readFile(resolve(process.cwd(), "migrations/001_create_auth_tables.sql"), "utf8");
  try {
    await databasePool().query(sql);
    console.log("Database migration completed");
  } finally {
    await databasePool().end();
  }
}

migrate().catch((error: unknown) => {
  console.error("Database migration failed", error);
  process.exitCode = 1;
});
