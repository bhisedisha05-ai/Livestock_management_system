from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy import text


def check_database_health(db):
    try:
        result = db.execute(text("SELECT 1"))
        print("DATABASE CONNECTED:", result.scalar())
        return True

    except Exception as e:
        print("====================================")
        print("DATABASE ERROR:")
        print(type(e).__name__)
        print(str(e))
        print("====================================")
        return False