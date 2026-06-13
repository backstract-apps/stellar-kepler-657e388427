

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-5afdbe4bfe8646a8b81c65818010ec34-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3ODEzNjI3MTIsInAiOnsicm9hIjp7Im5zIjpbIjAxOWVjMTdkLWQzMDEtN2I2Zi1iMTI2LWE5MjEyNmQ3MTZhNiJdfSwicnciOnsibnMiOlsiMDE5ZWMxN2QtZDMwMS03YjZmLWIxMjYtYTkyMTI2ZDcxNmE2Il19fSwicmlkIjoiMjEwZmVlMmYtN2UwZS00YTQzLTkyZWYtN2IxOTI5ODUyNWFjIn0.whTOA2YS2GypJS-6JDsmwW0GvNHDlcNrTl6orapT0o10dERxybJvQWIJTGfpnZSbq5qXcd13bQDoA09wvHazAg",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

