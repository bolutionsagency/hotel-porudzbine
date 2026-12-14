from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


# SQLite proverava strane ključeve tek kad se ovo uključi
@event.listens_for(Engine, "connect")
def ukljuci_strane_kljuceve(veza, zapis):
    kursor = veza.cursor()
    kursor.execute("PRAGMA foreign_keys = ON")
    kursor.close()
