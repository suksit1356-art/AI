# AI Authentication API

A starter authentication REST API using Node.js, TypeScript and Express.

## Requirements

- Node.js 20+
- npm

## Setup

```bash
npm install
cp .env.example .env
```

Set `JWT_ACCESS_SECRET` in `.env` to a random value of at least 32 characters.

## Development

```bash
npm run dev
```

The API runs on `http://localhost:3000`.

## Endpoints

- `GET /health` — health check
- `POST /api/auth/register` — create an account
- `POST /api/auth/login` — sign in and receive a short-lived access token

Example registration body:

```json
{ "email": "user@example.com", "password": "a-long-password-123" }
```

Example login body:

```json
{ "email": "user@example.com", "password": "a-long-password-123" }
```

## Important security notes

- Passwords are hashed with bcrypt (12 rounds); plaintext passwords are never stored.
- Access tokens are signed using a secret read from environment variables.
- The current user store is in-memory for this initial milestone. Users are lost when the server restarts and multiple server instances will not share accounts.
- Do not deploy this starter to production yet. The next milestone should add persistent database storage, refresh-token rotation/revocation, rate limiting, and automated tests.
