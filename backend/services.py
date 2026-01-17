from sqlalchemy.orm import Session
from models import User, Task
import auth

def create_user(db: Session, user_data):
    # Check if user exists
    db_user = db.query(User).filter(User.email == user_data.email).first()
    if db_user:
        return None
    
    hashed_password = auth.get_password_hash(user_data.password)
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

def authenticate_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None
    if not auth.verify_password(password, user.password):
        return None
    return user

def create_task(db: Session, title: str, description: str, duedate: str, priority: str, user_id: int):
    new_task = Task(
        title=title,
        description=description,
        duedate=duedate,
        priority=priority,
        user_id=user_id
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

def get_all_tasks(db: Session, user_id: int):
    tasks = db.query(Task).filter(Task.user_id == user_id).all()
    return tasks

def get_task_by_id(db: Session, task_id: int, user_id: int):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    return task

def update_task(db: Session, task_id: int, user_id: int, update_data):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not task:
        return None
    
    for key, value in update_data.dict().items():
        if value is not None:
            setattr(task, key, value)
    
    db.commit()
    db.refresh(task)
    return task

def delete_task(db: Session, task_id: int, user_id: int):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not task:
        return None
    
    db.delete(task)
    db.commit()
    return task