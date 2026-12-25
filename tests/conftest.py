import os

# Test settings. Set before the app is imported; they override the .env file.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters"
os.environ["GEMINI_API_KEY"] = "test-key"
