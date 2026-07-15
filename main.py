
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.generate import router as generate_router

app = FastAPI(
    title="Code Documentation Generator",
    description=(
        "Accepts a GitHub or Azure DevOps repository URL + PAT token, "
        "analyses the source code with Azure OpenAI, and returns a "
        "ready-to-use .docx documentation file."
    ),
    version="1.0.0",
)

# Allow only the frontend origin.
# Override via FRONTEND_ORIGIN env var for production deployments.
_frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[_frontend_origin],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
)

app.include_router(generate_router, prefix="/api/v1")

