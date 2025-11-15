from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from models import Base, Product, User, Purchase
from pydantic import BaseModel
from typing import List

DATABASE_URL = "sqlite:///sample.db"

engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})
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
    price: float
    in_stock: bool = True

class ProductOut(ProductCreate):
    id: int
    class Config:
        orm_mode = True

class UserCreate(BaseModel):
    name: str
    email: str

class UserOut(UserCreate):
    id: int
    class Config:
        orm_mode = True

class PurchaseCreate(BaseModel):
    user_id: int
    product_id: int

# Endpoints

@app.post("/products/", response_model=ProductOut)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    db_product = Product(**product.dict())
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
    db_user = User(**user.dict())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/users/", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    return users

@app.post("/purchases/")
def create_purchase(purchase: PurchaseCreate, db: Session = Depends(get_db)):
    db_purchase = Purchase(**purchase.dict())
    db.add(db_purchase)
    db.commit()
    db.refresh(db_purchase)
    return {"message": "Purchase recorded successfully"}

@app.get("/recommendations/{user_id}", response_model=List[ProductOut])
def get_recommendations(user_id: int, db: Session = Depends(get_db)):
    purchased_products_ids = db.query(Purchase.product_id).filter(Purchase.user_id == user_id).all()
    purchased_ids = [p[0] for p in purchased_products_ids]
    recommended_products = db.query(Product).filter(~Product.id.in_(purchased_ids)).all()
    return recommended_products
