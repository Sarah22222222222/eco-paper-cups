from db import get_connection
def get_all_produse():
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM produs")
    result=cursor.fetchall()
    conn.close()
    return result

def get_produs_by_id(produs_id):
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("SELECT *FROM produs WHERE id=%s", (produs_id,))
    result=cursor.fetchone()
    conn.close()
    return result

def get_produse_sub_stoc_critic():
    conn=get_connection()
    cursor= conn.cursor(dictionary=True)
    cursor.execute("""
          SELECT *FROM produs
        WHERE stoc_actual< stoc_critic
                   """)
    result=cursor.fetchall()
    conn.close()
    return result

def add_produs(data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO produs (denumire, capacitate_oz, pret, stoc_actual, stoc_critic)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        data["denumire"],
        int(data["capacitate_oz"]),
        float(data.get("pret_vanzare", 0) or 0),
        int(data.get("stoc_actual", 0) or 0),
        int(data["stoc_critic"])
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id}

def update_produs(produs_id, data):
    conn=get_connection()
    cursor=conn.cursor()
    cursor.execute("""
                   UPDATE produs
                   SET denumire=%s, capacitate_oz=%s, pret=%s, stoc_actual=%s, stoc_critic=%s WHERE id=%s
                   """, (
                       data["denumire"],
        data["capacitate_oz"],
        data["pret_vanzare"],
        data["stoc_actual"],
        data["stoc_critic"],
        produs_id
                   ))
    conn.commit()
    conn.close()


def delete_produs(produs_id):
        conn=get_connection()
        cursor=conn.cursor()
        cursor.execute("DELETE FROM produs WHERE id=%s", (produs_id,))
        conn.commit()
        conn.close()


def get_reteta_produs(produs_id):
        conn=get_connection()
        cursor=conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT rc.id, mp.denumire, mp.unitate_masura, rc.cantitate_necesara
            FROM raport_cantitate rc
            JOIN materie_prima mp ON mp.id = rc.id_mp
            WHERE rc.id_produs = %s
                       """, (produs_id,))
        result=cursor.fetchall()
        conn.close()
        return result


def add_reteta(produs_id, id_mp, cantitate):
        conn=get_connection()
        cursor=conn.cursor()
        cursor.execute("""
           INSERT INTO raport_cantitate (id_produs, id_mp, cantitate_necesara)
        VALUES (%s, %s, %s)
                       """, (produs_id, id_mp, cantitate))
        conn.commit()
        conn.close()


def delete_reteta(reteta_id):
        conn=get_connection()
        cursor=conn.cursor()
        cursor.execute("DELETE FROM raport_cantitate WHERE id=%s", (reteta_id,))
        conn.commit()
        conn.close()




        


