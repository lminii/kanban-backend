# app.py
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.responses import RedirectResponse
from strawberry.asgi import GraphQL
from auth import authenticate
from config import app_config
from gql.schema import schema


class AuthenticatedGraphQL(GraphQL):
    async def __call__(self, scope, receive, send):
        # GraphiQL (GET) is only reachable in debug; everything else needs a Clerk token.
        if scope["type"] == "http" and not (
            scope["method"] == "GET" and app_config.DEBUG
        ):
            user_id = await authenticate(Request(scope=scope))
            if user_id is None:
                response = JSONResponse(
                    {"errors": [{"message": "Unauthorized"}]}, status_code=401
                )
                await response(scope, receive, send)
                return
            scope["user_id"] = user_id
        await super().__call__(scope, receive, send)

    async def get_context(self, request, response):
        return {
            "request": request,
            "response": response,
            "user_id": request.scope.get("user_id"),
        }


graphql_app = AuthenticatedGraphQL(
    schema,
    debug=app_config.DEBUG,
    graphql_ide="graphiql" if app_config.DEBUG else None,
)

#  python3 -m venv .venv
# mac/linux: source .venv/bin/activate                         
# windows: .venv\Scripts\Activate.ps1
# uvicorn main:app --reload --host 0.0.0.0 --port 8080
app = Starlette()
app.add_middleware(
    CORSMiddleware,
    allow_origins=app_config.CLERK_AUTHORIZED_PARTIES,
    allow_headers=["*"],
    allow_methods=["*"],
    allow_credentials=True,
)

# Redirecting to /graphql from root.
@app.route("/")
async def root(_):
    return RedirectResponse(url="/graphql/")

# Mount the GraphQL app at the /graphql path
app.mount("/graphql/", graphql_app)

@app.route("/health")
async def health(_):
    return JSONResponse({"ok": True})
