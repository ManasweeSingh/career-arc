import os

os.environ["APP_NAME"] = "AI Career Coach API"
os.environ["DATABASE_URL"] = (
	"postgresql+psycopg://ai_career_coach:ai_career_coach@localhost:5432/ai_career_coach"
)
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-at-least-32-characters"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["COOKIE_SECURE"] = "false"
