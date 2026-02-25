from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from . import models, schemas, database
from .rbac import require_admin

router = APIRouter(prefix="/roles", tags=["Roles"])

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# CREATE ROLE (ADMIN ONLY)
@router.post("/", response_model=schemas.RoleResponse)
def create_role(
    role: schemas.RoleCreate,
    current_user_id: int = Query(...),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    existing = db.query(models.Role).filter(models.Role.name == role.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Role already exists")

    new_role = models.Role(name=role.name)
    db.add(new_role)
    db.commit()
    db.refresh(new_role)
    return new_role


# ASSIGN ROLE TO USER (ADMIN ONLY) 🔥 VERY IMPORTANT
@router.post("/assign")
def assign_role_to_user(
    user_id: int,
    role_id: int,
    current_user_id: int = Query(...),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    # Check user exists
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check role exists
    role = db.query(models.Role).filter(models.Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    # Prevent duplicate assignment
    existing = db.query(models.UserRole).filter(
        models.UserRole.user_id == user_id,
        models.UserRole.role_id == role_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Role already assigned to user")

    mapping = models.UserRole(user_id=user_id, role_id=role_id)
    db.add(mapping)
    db.commit()

    return {"message": f"Role '{role.name}' assigned to user {user_id}"}


# GET ALL ROLES (ADMIN ONLY)
@router.get("/")
def get_roles(
    current_user_id: int = Query(...),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    return db.query(models.Role).all()


# UPDATE ROLE (ADMIN ONLY)
@router.put("/{role_id}")
def update_role(
    role_id: int,
    role: schemas.RoleCreate,
    current_user_id: int = Query(...),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    db_role = db.query(models.Role).filter(models.Role.id == role_id).first()
    if not db_role:
        raise HTTPException(status_code=404, detail="Role not found")

    db_role.name = role.name
    db.commit()
    return db_role


# DELETE ROLE (ADMIN ONLY)
@router.delete("/{role_id}")
def delete_role(
    role_id: int,
    current_user_id: int = Query(...),
    db: Session = Depends(get_db),
    admin=Depends(require_admin)
):
    role = db.query(models.Role).filter(models.Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    db.delete(role)
    db.commit()
    return {"message": "Role deleted successfully"}