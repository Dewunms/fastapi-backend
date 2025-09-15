# ---------- Imports ----------
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext

from sqlalchemy import create_engine, Column, Integer, String, Float, Text, CheckConstraint, select
from sqlalchemy.orm import sessionmaker, declarative_base, Session as SASession


# ---------- Auth settings ----------
SECRET_KEY = "supersecretkey"          # change to a long random value in real life
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------- Fake user "database" (just for login) ----------
_FAKE_USER_DB = {
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("admin123"),
        "disabled": False,
    }
}

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_user(db: dict, username: str):
    return db.get(username)

def authenticate_user(username: str, password: str):
    user = get_user(_FAKE_USER_DB, username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ---------- FastAPI app ----------
app = FastAPI(title="Items API")

# allow React/Angular during dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React
        "http://localhost:5173",  # Vite
        "http://localhost:4200",  # Angular
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- SQLite database ----------
DATABASE_URL = "sqlite:///./app.db"  # local file app.db
engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

class ItemORM(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        CheckConstraint("price > 0", name="price_gt_zero"),
        CheckConstraint("quantity >= 0", name="quantity_non_negative"),
    )

def get_db():
    db: SASession = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


# ---------- Models (validation) ----------
class Item(BaseModel):
    model_config = {"from_attributes": True}
    id: int = Field(ge=1, description="Unique positive id")
    name: str = Field(min_length=2, max_length=50)
    description: Optional[str] = Field(default= None, max_length=200)
    price: float = Field(gt=0, description="Must be greater than zero")
    quantity: int = Field(ge=0, description="Cannot be negative")


# ---------- Auth dependency ----------
async def get_current_user(token: str = Depends(oauth2_scheme)):
    cred_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise cred_error
    except JWTError:
        raise cred_error

    user = get_user(_FAKE_USER_DB, username)
    if user is None:
        raise cred_error
    return user


# ---------- Routes ----------
@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form.username, form.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    token = create_access_token({"sub": user["username"]})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/")
def read_root():
    return {"message": "Welcome to my FastAPI project (SQLite)"}

@app.get("/items", response_model=List[Item])
def read_items(db: SASession = Depends(get_db)):
    return db.execute(select(ItemORM)).scalars().all()

@app.get("/items/{item_id}", response_model=Item)
def read_item(item_id: int, db: SASession = Depends(get_db)):
    obj = db.get(ItemORM, item_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Item not found")
    return obj

@app.post("/items", response_model=Item, status_code=201)
def create_item(item: Item, user: dict = Depends(get_current_user), db: SASession = Depends(get_db)):
    obj = ItemORM(**item.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, item: Item, user: dict = Depends(get_current_user), db: SASession = Depends(get_db)):
    obj = db.get(ItemORM, item_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Item not found")
    obj.name = item.name
    obj.description = item.description
    obj.price = item.price
    obj.quantity = item.quantity
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, user: dict = Depends(get_current_user), db: SASession = Depends(get_db)):
    obj = db.get(ItemORM, item_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(obj)
    db.commit()
    return
