import os

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import case, create_engine, distinct, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker, Session
from models import Base, Product, User, Purchase
from pydantic import BaseModel, ConfigDict, Field
from typing import List

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///sample.db")

engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})

@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, _):
    # SQLite ignores foreign keys unless this is switched on per connection
    dbapi_connection.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Product Recommendation API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic Schemas
class ProductCreate(BaseModel):
    name: str
    description: str
    price: float = Field(ge=0)
    in_stock: bool = True

class ProductOut(ProductCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class UserCreate(BaseModel):
    name: str
    email: str

class UserOut(UserCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class PurchaseCreate(BaseModel):
    user_id: int
    product_id: int

# Endpoints

@app.post("/products/", response_model=ProductOut)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    db_product = Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

@app.get("/products/", response_model=List[ProductOut])
def list_products(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    return products

@app.post("/users/", response_model=UserOut)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(**user.model_dump())
    db.add(db_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A user with this name or email already exists")
    db.refresh(db_user)
    return db_user

@app.get("/users/", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    return users

@app.post("/purchases/")
def create_purchase(purchase: PurchaseCreate, db: Session = Depends(get_db)):
    if db.get(User, purchase.user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")
    product = db.get(Product, purchase.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if not product.in_stock:
        raise HTTPException(status_code=409, detail="Product is out of stock")
    db_purchase = Purchase(**purchase.model_dump())
    db.add(db_purchase)
    db.commit()
    db.refresh(db_purchase)
    return {"message": "Purchase recorded successfully"}

@app.get("/recommendations/{user_id}", response_model=List[ProductOut])
def get_recommendations(user_id: int, db: Session = Depends(get_db)):
    """In-stock products the user hasn't bought, best match first.

    Users who share a purchase with this user are "similar". Products are ranked by
    how many similar users bought them, then by how many users bought them overall.
    """
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")

    purchased = select(Purchase.product_id).where(Purchase.user_id == user_id)
    similar_users = select(Purchase.user_id).where(
        Purchase.product_id.in_(purchased), Purchase.user_id != user_id
    )
    similar_buyers = func.count(distinct(case((Purchase.user_id.in_(similar_users), Purchase.user_id))))
    all_buyers = func.count(distinct(Purchase.user_id))

    return (
        db.query(Product)
        .outerjoin(Purchase, Purchase.product_id == Product.id)
        .filter(Product.in_stock.is_(True), Product.id.not_in(purchased))
        .group_by(Product.id)
        .order_by(similar_buyers.desc(), all_buyers.desc(), Product.id)
        .all()
    )
