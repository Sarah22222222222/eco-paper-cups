from db import get_connection

def get_all_furnizori():
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM furnizor")
    result= cursor.fetchall()
    conn.close()
    return result

def add_furnizor(data):
    conn=get_connection()
    cursor=conn.cursor()
    cursor.execute(
        "INSERT INTO furnizor (nume, timp_livrare, contact) VALUES (%s,%s,%s)",
        (data["nume"], data["timp_livrare"], data.get("contact"))

    )
    conn.commit()
    new_id=cursor.lastrowid
    conn.close()
    return {"id":new_id}

def update_furnizor(furnizor_id, data):
    conn=get_connection()
    cursor=conn.cursor()
    cursor.execute(
        "UPDATE furnizor SET nume=%s, timp_livrare=%s, contact=%s WHERE id=%s",
        (data["nume"], data["timp_livrare"], data.get("contact"),furnizor_id)

    )
    conn.commit()
    conn.close()

def delete_furnizor(furnizor_id):
    conn=get_connection()
    cursor=conn.cursor()
    cursor.execute("DELETE FROM furnizor WHERE id=%s", (furnizor_id,))
    conn.commit()
    conn.close()