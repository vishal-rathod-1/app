from fastapi import HTTPException, Depends, Query
from sqlalchemy.orm import Session
from . import models, database

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

# FINAL ADMIN CHECK (using mapping table - optimized RBAC)
def require_admin(
    current_user_id: int = Query(...),  # later replace with JWT
    db: Session = Depends(get_db)
):
    # Get admin role from roles table
    admin_role = db.query(models.Role).filter(
        models.Role.name == "admin"
    ).first()

    if not admin_role:
        raise HTTPException(
            status_code=403,
            detail="Admin role not configured in database"
        )

    # Check mapping: does user have admin role?
    user_role = db.query(models.UserRole).filter(
        models.UserRole.user_id == current_user_id,
        models.UserRole.role_id == admin_role.id
    ).first()

    if not user_role:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return current_user_id