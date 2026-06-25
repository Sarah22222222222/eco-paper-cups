from db import get_connection
from werkzeug.security import check_password_hash

CUI_FIRMA = "RO34517134"

def verifica_login(username, parola, cui):
    
    if cui.upper() != CUI_FIRMA.upper():
        return None

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT * FROM utilizator
        WHERE username = %s
    """, (username,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

   
    if not check_password_hash(user["parola"], parola):
        return None

    return user

def get_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM utilizator WHERE id=%s", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user
