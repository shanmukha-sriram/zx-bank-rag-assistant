from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import chat, health
from app.core.exceptions import EmptyQueryError, RAGError
from app.core.logging import configure_logging

# 1. Load environment variables first
load_dotenv()

# 2. Configure global logging format and output stream
configure_logging()

# 3. Initialize FastAPI application
app = FastAPI(title="ZX Bank AI Knowledge Assistant")

# Enable CORS for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Include application routers
app.include_router(health.router)
app.include_router(chat.router)


@app.exception_handler(EmptyQueryError)
async def empty_query_handler(request: Request, exc: EmptyQueryError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(RAGError)
async def rag_error_handler(request: Request, exc: RAGError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})
