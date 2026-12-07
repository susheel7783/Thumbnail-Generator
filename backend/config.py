import os  # Standard library module for reading environment variables from the operating system
from dotenv import load_dotenv  # Loads key-value pairs from a `.env` file into `os.environ`

# Read variables from a local `.env` file (if present) so secrets stay out of Git/source code
load_dotenv()

# API credentials loaded from the environment; defaults to an empty string "" if missing
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")          # Used to call OpenAI APIs (e.g., text/image generation)
IMAGEKIT_PRIVATE_KEY = os.getenv("IMAGEKIT_PRIVATE_KEY", "")  # Secret server-side key for ImageKit uploads/auth
IMAGEKIT_PUBLIC_KEY = os.getenv("IMAGEKIT_PUBLIC_KEY", "")    # Public key identifying your ImageKit account
IMAGEKIT_URL_ENDPOINT = os.getenv("IMAGEKIT_URL_ENDPOINT", "")  # Base URL where your ImageKit media is served

# SQLite connection string: stores database tables in a local file named `thumbnailbuilder.db`
# in the current working directory (`./`)
DATABASE_URL = "sqlite:///./thumbnailbuilder.db"
