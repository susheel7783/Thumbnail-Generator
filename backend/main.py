import logging  # Standard library module for logging app events and errors
from contextlib import asynccontextmanager  # Lets us write an async startup/shutdown context manager

from fastapi import FastAPI  # Main web framework class
from fastapi.middleware.cors import CORSMiddleware  # Middleware to allow browser requests from other origins

from database import create_tables  # Helper that creates SQLModel tables on startup
from routes import router  # APIRouter containing your thumbnail/job endpoints


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs code when the FastAPI app starts up (before `yield`) and when it shuts down
    (after `yield`).
    """
    # Ensure all database tables exist before any incoming requests are handled
    create_tables()

    # Hand control over to FastAPI to serve requests while the app is running
    yield

    # Optional cleanup code after `yield` runs when the server stops (none needed here)


# Create the main FastAPI application instance with a title and lifespan hook
app = FastAPI(
    title="youtube thumbnail generator API",
    lifespan=lifespan,
)

# Configure CORS (Cross-Origin Resource Sharing) so a frontend running on a different
# port/origin (like a Vite/React dev server at localhost:5173) can call this backend API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Only allow requests from this frontend URL
    allow_credentials=True,                   # Allow cookies / auth headers across origins
    allow_methods=["*"],                      # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],                      # Allow all request headers (such as Content-Type)
)

# Register all routes defined in `routes.py` onto the FastAPI app
app.include_router(router)
