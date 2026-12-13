# Kanban Backend

GraphQL API for the Kanban board. Handles boards, columns, cards, drag-and-drop ordering, and member invites.

## Why I Built This

Wanted to build a GraphQL backend from scratch in Python. Not Django, not FastAPI's auto-generated REST, just a schema built from types. Also needed to solve the drag-and-drop ordering problem on the server side.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/stack-dark.png">
  <img alt="Architecture of Kanban: the Next.js frontend on Cloudflare Workers sends GraphQL requests through a Worker to a Strawberry GraphQL API in a Cloudflare Container, backed by MongoDB Atlas. Clerk handles sign-in on the frontend and token checks on the API. The contact form uses Turnstile and Resend." src="docs/stack.png">
</picture>

## Tech Decisions

### Strawberry GraphQL over Ariadne/Graphene

Strawberry uses Python type hints to define the schema. No separate SDL files. You write a dataclass, it becomes a GraphQL type. Feels natural if you're already using type hints.

```python
@strawberry.type
class Card:
    id: str
    title: str
    order: int
```

Queries and mutations are functions with type annotations, and the schema is generated from those.

### Starlette Instead of Full FastAPI

FastAPI is overkill when your entire API is one GraphQL endpoint. Starlette gives you the ASGI foundation (routing, middleware, request and response handling) without the REST-focused extras. Strawberry plugs directly into Starlette's routing.

The app has three routes: `/graphql/` for the API, `/` redirects there, and `/health` for container health checks.

### MongoDB with PyMongo (Sync Driver)

Chose MongoDB because the data is document-shaped. A board contains columns, columns contain cards. That maps directly to referenced collections.

PyMongo is the synchronous driver for MongoDB.
The resolvers are plain functions that block while a query runs, so a slow query holds the event loop for that request.
For a single-user board app that trade is worth the simpler code; an async driver is the fix if the load ever justifies it.

The schema is denormalized where it helps. Cards store `board_id` even though they belong to a column, so I can query "all cards for this user across all boards" without joins.

### Clerk Session Tokens for Auth

The frontend uses Clerk for OAuth.
The backend validates the Clerk session token that comes in the Authorization header with `clerk-backend-api`, checking the signature against Clerk's JWKS and the `azp` claim against `CLERK_AUTHORIZED_PARTIES`, then reads the user id from the `sub` claim.

Every request to `/graphql/` needs a valid token; without one the backend returns 401.
Resolvers read the user id from the GraphQL context instead of trusting the `userId` argument.

No session management or token refresh logic on the backend. Clerk handles that. The backend is stateless. It validates tokens and checks ownership.

## The Drag-and-Drop Problem

This was the interesting part. When you drag a card from position 3 to position 1, you need to update the `order` field on multiple cards. The naive approach renumbers every card in the column from 0 to n. Works, but it rewrites cards that never moved.

I keep `order` as a dense integer sequence per column and shift only the range between the old and new positions. Moving a card up increments every card in `[new, old)` by one; moving it down decrements `(old, new]`. That is one `update_many` with an `$inc`, then one update for the card itself. The helpers live in `utils/dnd.py`.

Cross-column moves are two of those operations: close the gap in the source column, open a slot in the target column, then write the card's new `column_id` and `order`. The `move_card` mutation does all of that in one resolver.

## Cascade Deletes

When you delete a board, its columns and cards need to go too. MongoDB doesn't have foreign key constraints, so I handle this in the resolver:

1. Delete all cards where `board_id` matches
2. Delete all columns where `board_id` matches  
3. Delete the board

Same pattern for columns. Delete the column's cards first, then the column.

## Stuff I Learned

**Async all the way or not at all.** Mixing sync and async database calls in the same codebase gets messy.
Picking sync PyMongo everywhere forced that consistency: every resolver that touches the database is an ordinary function, and Strawberry runs them fine under an async ASGI app.

**GraphQL error handling is different.** In REST you return status codes. In GraphQL, you return data with an `errors` array. Strawberry turns raised exceptions into GraphQL errors, but the message is all the client gets, so it has to say what to do next.

**MongoDB ObjectId serialization.** Mongo uses `ObjectId` for `_id`, but GraphQL wants strings. Every document that comes out of the database goes through a serializer that converts `_id` to `id` as a string. Small thing, easy to forget.

## Stack

| What | Why |
|------|-----|
| Python 3.12 | Current stable |
| Starlette | Minimal ASGI framework |
| Strawberry | Type-hint-based GraphQL |
| MongoDB (Atlas) + PyMongo | Document store, sync driver |
| Clerk session tokens | Auth without managing sessions |
| Uvicorn | ASGI server |
| Cloudflare Containers | Runs the Docker image behind a Worker |

## Deployment

The API runs on Cloudflare Containers and is served at `https://api.kanban.minii.dev/graphql/`, a Custom Domain on the Worker.
`wrangler.jsonc` points a single `lite` container instance at the `Dockerfile`, and `src/index.ts` is a thin Worker that forwards every request to that instance.
The container sleeps after 4 hours without traffic and cold-starts in a few seconds on the next request.

```
npx wrangler deploy
```

Docker Desktop must be running because wrangler builds the image locally.
Secrets (`MONGO_URI` and friends) live in Cloudflare and are set with `npx wrangler secret put <NAME>`; non-secret vars are in `wrangler.jsonc`.
The `CLERK_AUTHORIZED_PARTIES` var is read by the container at start, so changing it needs a container rollout, not just a redeploy.
Local development still uses `uvicorn main:app --reload --host 0.0.0.0 --port 8080`, since `wrangler dev` cannot run containers on Windows.
