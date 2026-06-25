from db import get_connection

def get_all_clienti():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM client ORDER BY denumire_firma")
    result = cursor.fetchall()
    conn.close()
    return result

def get_client_by_id(client_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def add_client(data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO client (denumire_firma, cui, adresa_livrare)
        VALUES (%s, %s, %s)
    """, (data["denumire_firma"], data.get("cui"), data.get("adresa_livrare")))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id}

def update_client(client_id, data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE client
        SET denumire_firma=%s, cui=%s, adresa_livrare=%s
        WHERE id=%s
    """, (data["denumire_firma"], data.get("cui"), data.get("adresa_livrare"), client_id))
    conn.commit()
    conn.close()

def delete_client(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM client WHERE id=%s", (client_id,))
    conn.commit()
    conn.close()