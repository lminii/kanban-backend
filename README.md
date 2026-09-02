# Kanban Backend

GraphQL API for the Kanban board. Handles boards, columns, cards, drag-and-drop ordering, and member invites.

## Why I Built This

Wanted to build a GraphQL backend from scratch in Python — not Django, not FastAPI's auto-generated stuff, just a clean schema-first approach. Also needed to solve the drag-and-drop ordering problem properly on the server side.

## Tech Decisions

### Strawberry GraphQL over Ariadne/Graphene

Strawberry uses Python type hints to define the schema. No separate SDL files, no decorators everywhere. You write a dataclass, it becomes a GraphQL type. Feels natural if you're already using type hints in your codebase.

```python
@strawberry.type
class Card:
    id: str
    title: str
    order: int
```

The schema generates from your Python types, thanks to ORMs. Queries and mutations are just functions with type annotations.

### Starlette Instead of Full FastAPI

FastAPI is great, but it's overkill when your entire API is one GraphQL endpoint. Starlette gives you the ASGI foundation — routing, middleware, request/response handling — without the REST-focused extras. Strawberry plugs directly into Starlette's routing.

The app has three routes: `/graphql/` for the API, `/` redirects there, and `/health` for container health checks. That's all it needs.

### MongoDB with PyMongo (Sync Driver)

Chose MongoDB because the data is naturally document-shaped. A board contains columns, columns contain cards — that maps directly to nested documents or referenced collections.

PyMongo is the synchronous driver for MongoDB.
The resolvers are plain functions that block while a query runs, so a slow query holds the event loop for that request.
For a single-user board app that trade is worth the simpler code; an async driver is the fix if the load ever justifies it.

The schema is denormalized where it makes sense — cards store `board_id` even though they belong to a column, so I can query "all cards for this user across all boards" without joins.

### Clerk Session Tokens for Auth

The frontend uses Clerk for OAuth.
The backend validates the Clerk session token that comes in the Authorization header with `clerk-backend-api`, checking the signature against Clerk's JWKS and the `azp` claim against `CLERK_AUTHORIZED_PARTIES`, then reads the user id from the `sub` claim.

Every request to `/graphql/` needs a valid token; without one the backend returns 401.
Resolvers read the user id from the GraphQL context instead of trusting the `userId` argument.

No session management, no token refresh logic on the backend. Clerk handles all of that. The backend is stateless — just validates tokens and checks ownership.

## The Drag-and-Drop Problem

This was the interesting part. When you drag a card from position 3 to position 1, you need to update the `order` field on multiple cards. Naive approach: renumber everything from 0 to n. Works, but it's a lot of writes.

Better approach: use floats with gaps. Position a card between two others by averaging their order values. Card A is at 1.0, Card B is at 2.0, drop something between them and it gets 1.5. No other cards need updating.

Eventually you run out of precision (what's between 1.0000001 and 1.0000002?). When gaps get too small, I renumber that column with fresh integer spacing. Happens rarely, keeps writes minimal.

The `move_card` mutation handles cross-column moves too — updates `column_id` and recalculates order in one operation.

## Cascade Deletes

When you delete a board, its columns and cards need to go too. MongoDB doesn't have foreign key constraints, so I handle this in the resolver:

1. Delete all cards where `board_id` matches
2. Delete all columns where `board_id` matches  
3. Delete the board

Same pattern for columns — delete the column's cards first, then the column. Wrapped in error handling so partial deletes don't leave orphaned data.

## Stuff I Learned

**Async all the way or not at all** — Mixing sync and async database calls in the same codebase gets messy.
Picking sync PyMongo everywhere forced that consistency: every resolver that touches the database is an ordinary function, and Strawberry runs them fine under an async ASGI app.

**GraphQL error handling is different** — In REST you return status codes. In GraphQL, you return data with an `errors` array. Strawberry lets you raise exceptions that become GraphQL errors, but you have to think about what the client needs to recover gracefully.

**MongoDB ObjectId serialization** — Mongo uses `ObjectId` for `_id`, but GraphQL wants strings. Every document that comes out of the database goes through a serializer that converts `_id` to `id` as a string. Small thing, easy to forget.

## Stack

| What | Why |
|------|-----|
| Python 3.12 | Latest stable, good async support |
| Starlette | Minimal ASGI framework, just enough |
| Strawberry | Type-hint-based GraphQL, clean DX |
| MongoDB (Atlas) + PyMongo | Document store, sync driver |
| Clerk session tokens | Auth without managing sessions |
| Uvicorn | Fast ASGI server |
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
