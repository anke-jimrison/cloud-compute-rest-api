from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel

DATABASE_URL = "sqlite:///./compute_instances.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ComputeInstance(Base):
   __tablename__ = "instances"
   id = Column(Integer, primary_key=True, index=True)
   label = Column(String, unique=True, index=True)
   region = Column(String, default="ap-south")
   plan = Column(String, default="g6-nanode-1")
   status = Column(String, default="running")

Base.metadata.create_all(bind=engine)

class InstanceCreate(BaseModel):
    label: str
    region: str = "ap-south"
    plan: str = "g6-nanode-1"

class InstanceResponse(InstanceCreate):
    id: int
    status: str
    class Config:
        from_attributes = True

app = FastAPI(title="Cloud Compute Instance REST API", version="1.0.0")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/v1/instances", response_model=InstanceResponse, status_code=status.HTTP_201_CREATED)
def create_instance(payload: InstanceCreate, db: Session = Depends(get_db)):
    existing = db.query(ComputeInstance).filter(ComputeInstance.label == payload.label).first()
    if existing:
        raise HTTPException(status_code=400, detail="Instance label already exists")
    new_instance = ComputeInstance(**payload.model_dump())
    db.add(new_instance)
    db.commit()
    db.refresh(new_instance)
    return new_instance

@app.get("/api/v1/instances", response_model=list[InstanceResponse])
def list_instances(db: Session = Depends(get_db)):
    return db.query(ComputeInstance).all()

@app.delete("/api/v1/instances/{instance_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_instance(instance_id: int, db: Session = Depends(get_db)):
    instance = db.query(ComputeInstance).filter(ComputeInstance.id == instance_id).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instance not found")
    db.delete(instance)
    db.commit()