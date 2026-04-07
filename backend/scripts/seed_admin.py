"""
Seed initial admin user
Run this after running Alembic migrations
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session
import bcrypt

from app.db.session import SessionLocal
from app.models.user import User, UserRole


def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def seed_admin_user():
    """Create initial super admin user"""
    
    db: Session = SessionLocal()
    
    try:
        # Check if admin already exists
        existing_admin = db.query(User).filter(User.username == "admin").first()
        
        if existing_admin:
            print("❌ Admin user already exists!")
            print(f"   Username: {existing_admin.username}")
            print(f"   Email: {existing_admin.email}")
            return
        
        # Create super admin
        admin_user = User(
            username="admin",
            email="admin@rig-system.local",
            password_hash=hash_password("admin123"),  # Change in production!
            full_name="System Administrator",
            role=UserRole.SUPER_ADMIN,
            team="IT",
            location="HQ",
            is_active=True,
            force_password_change=True  # Force change on first login
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print("✅ Super admin user created successfully!")
        print(f"   Username: admin")
        print(f"   Password: admin123")
        print(f"   Email: admin@rig-system.local")
        print(f"   Role: {admin_user.role.value}")
        print("\n⚠️  IMPORTANT: Change password on first login!")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_admin_user()