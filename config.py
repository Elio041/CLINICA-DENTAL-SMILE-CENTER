import os

uri = os.environ.get("DATABASE_URL", "sqlite:///clinica.db")

if uri.startswith("postgres://"):
    uri = uri.replace("postgres://", "postgresql://", 1)

if uri.startswith("postgresql://"):
    uri = uri.replace("postgresql://", "postgresql+psycopg2://", 1)

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "clave-de-desarrollo")
    SQLALCHEMY_DATABASE_URI = uri
    SQLALCHEMY_TRACK_MODIFICATIONS = False