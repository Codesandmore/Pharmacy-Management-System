from sqlmodel import Session, select
from passlib.context import CryptContext
from app.models import User, UserRole, Item, Cabinet, Drawer, Box, Location
from app.encoding import encode
from app.db.session import engine
from datetime import date

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_admin_user(session: Session):
    """Create default admin user"""
    admin = session.get(User, 1)
    if admin:
        return admin
    
    from app.config import settings
    
    admin = User(
        username=settings.admin_username,
        password_hash=pwd_context.hash(settings.admin_password),
        role=UserRole.ADMIN,
        is_active=True
    )
    session.add(admin)
    session.commit()
    session.refresh(admin)
    return admin


def create_sample_items(session: Session):
    """Create sample pharmaceutical items"""
    items_data = [
        {"item_code": "PAR500", "name": "Paracetamol", "form": "tablet", "strength": "500mg", "unit": "pieces"},
        {"item_code": "IBU400", "name": "Ibuprofen", "form": "tablet", "strength": "400mg", "unit": "pieces"},
        {"item_code": "AMX250", "name": "Amoxicillin", "form": "capsule", "strength": "250mg", "unit": "pieces"},
        {"item_code": "CET100", "name": "Cetirizine", "form": "tablet", "strength": "10mg", "unit": "pieces"},
        {"item_code": "ORS500", "name": "ORS Solution", "form": "powder", "strength": "500ml", "unit": "sachets"},
    ]
    
    for item_data in items_data:
        existing = session.exec(select(Item).where(Item.item_code == item_data["item_code"])).first()
        if not existing:
            item = Item(**item_data)
            session.add(item)
    
    session.commit()


def create_sample_locations(session: Session):
    """Create sample storage locations"""
    # Create cabinets
    for cab_num in range(1, 11):  # 10 cabinets
        cabinet_code = f"C{cab_num:02d}"
        existing_cabinet = session.exec(select(Cabinet).where(Cabinet.code == cabinet_code)).first()
        if not existing_cabinet:
            cabinet = Cabinet(code=cabinet_code, description=f"Cabinet {cab_num}")
            session.add(cabinet)
            session.commit()
            session.refresh(cabinet)
        else:
            cabinet = existing_cabinet
        
        # Create drawers for each cabinet
        for drawer_num in range(1, 11):  # 10 drawers per cabinet
            drawer_code = f"D{drawer_num:02d}"
            existing_drawer = session.exec(select(Drawer).where(
                Drawer.cabinet_id == cabinet.id,
                Drawer.code == drawer_code
            )).first()
            if not existing_drawer:
                drawer = Drawer(
                    cabinet_id=cabinet.id,
                    code=drawer_code,
                    description=f"Drawer {drawer_num}"
                )
                session.add(drawer)
                session.commit()
                session.refresh(drawer)
            else:
                drawer = existing_drawer
            
            # Create boxes for each drawer
            for box_num in range(1, 11):  # 10 boxes per drawer
                box_code = f"B{box_num:02d}"
                existing_box = session.exec(select(Box).where(
                    Box.drawer_id == drawer.id,
                    Box.code == box_code
                )).first()
                if not existing_box:
                    box = Box(
                        drawer_id=drawer.id,
                        code=box_code,
                        description=f"Box {box_num}"
                    )
                    session.add(box)
                    session.commit()
                    session.refresh(box)
                else:
                    box = existing_box
                
                # Create location with encoded location code
                location_code = encode(cab_num, drawer_num, box_num)
                existing_location = session.exec(select(Location).where(
                    Location.location_code == location_code
                )).first()
                if not existing_location:
                    location = Location(
                        cabinet_id=cabinet.id,
                        drawer_id=drawer.id,
                        box_id=box.id,
                        location_code=location_code
                    )
                    session.add(location)
    
    session.commit()


def seed_database():
    """Seed database with initial data"""
    with Session(engine) as session:
        print("Creating admin user...")
        create_admin_user(session)
        
        print("Creating sample items...")
        create_sample_items(session)
        
        print("Creating sample locations...")
        create_sample_locations(session)
        
        print("Database seeded successfully!")


if __name__ == "__main__":
    # Import models to ensure they're registered
    from app.models import *
    
    print("Creating database tables...")
    from app.db.session import create_db_and_tables
    create_db_and_tables()
    
    print("Seeding database...")
    seed_database()