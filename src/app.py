"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
from pathlib import Path

try:
    from .database import ActivityDatabase
except ImportError:
    from database import ActivityDatabase

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

database_path = os.environ.get(
    "ACTIVITIES_DATABASE",
    str(current_dir / "data" / "activities.db"),
)
database = ActivityDatabase(database_path)


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return database.get_activities()


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    status, _ = database.signup(activity_name, email)
    if status == "not_found":
        raise HTTPException(status_code=404, detail="Activity not found")
    if status == "already_registered":
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )
    if status == "full":
        raise HTTPException(
            status_code=400,
            detail="Activity is full"
        )
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    status = database.unregister(activity_name, email)
    if status == "not_found":
        raise HTTPException(status_code=404, detail="Activity not found")
    if status == "not_registered":
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )
    return {"message": f"Unregistered {email} from {activity_name}"}
