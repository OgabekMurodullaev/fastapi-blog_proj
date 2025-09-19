from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database.connection import engine
from models.blog import Base
from routes import auth, blog


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()

app = FastAPI(
    title="Blog API",
    description="FastAPI bilan asinxron Blog API loyihasi",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(auth.router)
app.include_router(blog.router)

@app.get("/")
async def root():
    return {"message": "FastAPIdagi birinchi bo'lmagan loyihamga xush kelibsiz!"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "async": True}