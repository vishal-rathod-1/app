from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from . import models, schemas, database
from .utils import hash_password
from .rbac import require_admin # ADD THIS LINE

router = APIRouter(prefix="/users", tags=["Users"])

# DB Dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# CREATE USER
@router.post("/", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = models.User(
        name=user.name,
        email=user.email,
        password=hash_password(user.password),
        role=user.role  # 🔥 THIS LINE WAS MISSING
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

# GET ALL USERS
@router.get("/")
def get_users(db: Session = Depends(get_db)):
    return db.query(models.User).all()

# GET SINGLE USER
@router.get("/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# UPDATE USER
@router.put("/{user_id}")
def update_user(user_id: int, updated: schemas.UserCreate, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.name = updated.name
    user.email = updated.email
    user.password = hash_password(updated.password)

    db.commit()
    return user


from fastapi import Query

# ONLY ADMIN CAN DELETE USERS
@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    current_user_id: int = Query(...),  # who is making the request
    db: Session = Depends(get_db)
):
    # Get the current user (actor)
    current_user = db.query(models.User).filter(
        models.User.id == current_user_id
    ).first()

    if not current_user:
        raise HTTPException(status_code=404, detail="Current user not found")

    # RBAC CHECK (real admin verification)
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied. admin role required"
        )

    # Prevent admin deleting themselves (best practice)
    if user_id == current_user_id:
        raise HTTPException(
            status_code=400,
            detail="Admin cannot delete themselves"
        )

    # Get target user to delete
    user = db.query(models.User).filter(
        models.User.id == user_id
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully by admin"}