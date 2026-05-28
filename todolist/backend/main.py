from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from database import engine, Base
from routers import categories, tags, todos

app = FastAPI(title="Todo API", version="1.0.0")

app.include_router(categories.router)
app.include_router(tags.router)
app.include_router(todos.router)

app.mount("/", StaticFiles(directory="static", html=True), name="static")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
