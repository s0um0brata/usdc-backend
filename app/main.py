from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.database_routes import router as database_router
from app.routes.blockchain_routes import router as blockchain_router
from app.routes.usdc_routes import router as usdc_router
from app.routes.ai_routes import router as ai_router

from app.database.indexes import create_database_indexes

from app.database.connection import (
    connect_to_mongodb,
    close_mongodb_connection,
)

from app.blockchain.ethereum import (
    connect_to_ethereum,
    close_ethereum_connection,
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Startup
    await connect_to_mongodb()
    await create_database_indexes()
    await connect_to_ethereum()

    print("USDC Analytics services initialized!")

    try:
        yield

    finally:
        # Shutdown
        await close_ethereum_connection()
        await close_mongodb_connection()


app = FastAPI(
    title="USDC Analytics API",
    description="Backend API for USDC Blockchain Analytics Dashboard",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(blockchain_router)
app.include_router(database_router)
app.include_router(usdc_router)
app.include_router(ai_router)


# CORS Configuration
origins = [
    "http://localhost:5173",
    "https://usdc-frontend-alpha.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "success": True,
        "message": "Welcome to USDC Analytics API",
        "version": "1.0.0",
    }


@app.get("/api/health")
async def health_check():
    return {
        "success": True,
        "status": "healthy",
        "service": "USDC Analytics Backend",
    }
