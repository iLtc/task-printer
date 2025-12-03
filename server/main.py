from typing import Annotated
import os

from fastapi import Depends, FastAPI
from sqlmodel import Session, SQLModel, Field, create_engine, select, delete


class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    text: str

if not os.path.exists("data"):
    os.makedirs("data", exist_ok=True)

sqlite_file_name = "data/database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

app = FastAPI()


@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.get("/")
def read_root() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tasks")
def read_tasks(session: SessionDep) -> list[Task]:
    tasks = session.exec(select(Task)).all()

    return tasks


@app.post("/tasks")
def create_tasks(tasks: list[Task], session: SessionDep) -> list[Task]:
    session.add_all(tasks)
    session.commit()

    for task in tasks:
        session.refresh(task)

    return tasks


@app.delete("/tasks")
def delete_tasks(ids: list[int], session: SessionDep) -> dict[str, str]:
    session.exec(delete(Task).where(Task.id.in_(ids)))
    session.commit()

    return {"status": "ok"}