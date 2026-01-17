from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, services, auth
import os
import shutil

router = APIRouter()

# Create uploads folder
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

@router.post("/signup")
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = services.create_user(db, user)
    if not db_user:
        return {"success": False, "message": "Email already registered"}
    return {"success": True, "message": "User created successfully"}

@router.post("/login")
def login(user_data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = services.authenticate_user(db, user_data.email, user_data.password)
    if not user:
        return {"success": False, "message": "Incorrect email or password"}
    
    access_token = auth.create_access_token(data={"sub": user.email})
    return {"success": True, "access_token": access_token, "token_type": "bearer"}

@router.post("/tasks")
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    new_task = services.create_task(
        db=db,
        title=task.title,
        description=task.description,
        duedate=task.duedate,
        priority=task.priority,
        user_id=current_user.id
    )
    return {"success": True, "message": "Task created", "task_id": new_task.id}

@router.get("/tasks")
def get_tasks(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    tasks = services.get_all_tasks(db, current_user.id)
    return tasks

@router.put("/tasks/{task_id}")
def update_task(
    task_id: int,
    task_update: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    updated_task = services.update_task(db, task_id, current_user.id, task_update)
    if not updated_task:
        return {"success": False, "message": "Task not found"}
    return {"success": True, "message": "Task updated"}

@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    deleted = services.delete_task(db, task_id, current_user.id)
    if not deleted:
        return {"success": False, "message": "Task not found"}
    return {"success": True, "message": "Task deleted"}

# File upload endpoint
@router.post("/tasks/{task_id}/upload")
async def upload_file(
    task_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Check if task exists and belongs to user
    task = services.get_task_by_id(db, task_id, current_user.id)
    if not task:
        return {"success": False, "message": "Task not found"}
    
    # Check file type (only allow PDF and images)
    allowed_types = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.bmp']
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_types:
        return {"success": False, "message": "File type not allowed. Use PDF or images only."}
    
    # Create unique filename
    filename = f"task_{task_id}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    # Save the file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Update task with filename
    task.filename = filename
    db.commit()
    
    return {"success": True, "message": "File uploaded successfully", "filename": filename}

# Get file endpoint (to download/view files)
@router.get("/tasks/{task_id}/file")
def get_file(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    task = services.get_task_by_id(db, task_id, current_user.id)
    if not task or not task.filename:
        return {"success": False, "message": "File not found"}
    
    file_path = os.path.join(UPLOAD_DIR, task.filename)
    if not os.path.exists(file_path):
        return {"success": False, "message": "File not found"}
    
    return {"success": True, "filename": task.filename, "file_path": file_path}