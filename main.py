from fastapi import FastAPI
from .database import Base, engine
from . import models
from .user import router as user_router
from .roles import router as role_router


# Create tables automatically
Base.metadata.create_all(bind=engine)

app = FastAPI(title="User CRUD API")

app.include_router(user_router)
app.include_router(role_router) 