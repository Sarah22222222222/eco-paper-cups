from db import get_connection


def get_all_comenzi():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.id, cl.denumire_firma, c.data, c.status_comanda
        FROM comanda c
        JOIN client cl ON cl.id = c.id_client
        ORDER BY c.data DESC
    """)
    result = cursor.fetchall()
    conn.close()
    return result

def get_all_comenzi_filtrat(firma='', status='', data_start='', data_end=''):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT c.id, cl.denumire_firma, c.data, c.status_comanda,
               COALESCE(SUM(dc.cantitate * dc.pret_vanzare * (1 - dc.discount/100)), 0) AS valoare_totala
        FROM comanda c
        JOIN client cl ON cl.id = c.id_client
        LEFT JOIN detaliu_comanda dc ON dc.id_comanda = c.id
        WHERE 1=1
    """
    params = []

    if firma:
        query += " AND cl.denumire_firma LIKE %s"
        params.append(f"%{firma}%")

    if status:
        query += " AND c.status_comanda = %s"
        params.append(status)

    if data_start:
        query += " AND c.data >= %s"
        params.append(data_start)

    if data_end:
        query += " AND c.data <= %s"
        params.append(data_end)

    query += " GROUP BY c.id, cl.denumire_firma, c.data, c.status_comanda ORDER BY c.data DESC"

    cursor.execute(query, params)
    result = cursor.fetchall()
    conn.close()
    return result

def get_comanda_by_id(comanda_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.id, c.data, c.status_comanda,
               cl.denumire_firma, cl.adresa_livrare
        FROM comanda c
        JOIN client cl ON cl.id = c.id_client
        WHERE c.id = %s
    """, (comanda_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_detalii_comanda(comanda_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT dc.id, p.denumire, dc.cantitate,
               dc.pret_vanzare, dc.discount,
               ROUND(dc.cantitate * dc.pret_vanzare * (1 - dc.discount/100), 2) AS total_linie
        FROM detaliu_comanda dc
        JOIN produs p ON p.id = dc.id_produs
        WHERE dc.id_comanda = %s
    """, (comanda_id,))
    result = cursor.fetchall()
    conn.close()
    return result

def add_comanda(data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO comanda (id_client, data, status_comanda)
        VALUES (%s, %s, %s)
    """, (data["id_client"], data["data"], data["status_comanda"]))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id}

def update_status(comanda_id, status):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT status_comanda FROM comanda WHERE id=%s", (int(comanda_id),))
    comanda_veche = cursor.fetchone()

    if status == 'expediata' and comanda_veche["status_comanda"] != 'expediata':
        
        cursor.execute("""
            SELECT dc.id_produs, dc.cantitate, p.denumire, p.stoc_actual
            FROM detaliu_comanda dc
            JOIN produs p ON p.id = dc.id_produs
            WHERE dc.id_comanda = %s
        """, (int(comanda_id),))
        detalii = cursor.fetchall()

        erori = []
        for d in detalii:
            if int(d["stoc_actual"]) < int(d["cantitate"]):
                erori.append(
                    f"{d['denumire']}: necesar {d['cantitate']} buc, "
                    f"disponibil {d['stoc_actual']} buc"
                )

        if erori:
            conn.close()
            return {"eroare": "Stoc insuficient pentru produse:\n" + "\n".join(erori)}

       
        for d in detalii:
            cursor.execute("""
                UPDATE produs
                SET stoc_actual = stoc_actual - %s
                WHERE id = %s
            """, (int(d["cantitate"]), int(d["id_produs"])))

    cursor.execute("""
        UPDATE comanda SET status_comanda=%s WHERE id=%s
    """, (status, int(comanda_id)))
    conn.commit()
    conn.close()
    return {"succes": True}

def delete_comanda(comanda_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM detaliu_comanda WHERE id_comanda=%s", (comanda_id,))
    cursor.execute("DELETE FROM livrare WHERE id_comanda=%s", (comanda_id,))
    cursor.execute("DELETE FROM comanda WHERE id=%s", (comanda_id,))
    conn.commit()
    conn.close()

def add_detaliu_comanda(comanda_id, id_produs, cantitate, pret_vanzare, discount):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    
    cursor.execute("""
        SELECT denumire, stoc_actual FROM produs WHERE id = %s
    """, (id_produs,))
    produs = cursor.fetchone()

    if not produs or int(produs["stoc_actual"]) < int(cantitate):
        conn.close()
        return {
            "eroare": f"Stoc insuficient pentru {produs['denumire']}: "
                      f"disponibil {produs['stoc_actual']} buc, "
                      f"solicitat {cantitate} buc"
        }

    
    cursor.execute("""
        INSERT INTO detaliu_comanda (id_comanda, id_produs, cantitate, pret_vanzare, discount)
        VALUES (%s, %s, %s, %s, %s)
    """, (comanda_id, id_produs, cantitate, pret_vanzare, discount))
    conn.commit()
    conn.close()
    return {"succes": True}

def delete_detaliu(detaliu_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM detaliu_comanda WHERE id=%s", (detaliu_id,))
    conn.commit()
    conn.close()

def get_livrare(comanda_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM livrare WHERE id_comanda=%s", (comanda_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def add_livrare(comanda_id, data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO livrare (id_comanda, data, awb)
        VALUES (%s, %s, %s)
    """, (comanda_id, data["data"], data.get("awb", "")))
    cursor.execute("""
        UPDATE comanda SET status_comanda='expediata' WHERE id=%s
    """, (comanda_id,))
    conn.commit()
    conn.close()

def get_statistici_comenzi():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total FROM comanda")
    total = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM comanda WHERE status_comanda='preluata'")
    preluate = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM comanda WHERE status_comanda='in pregatire'")
    in_pregatire = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM comanda WHERE status_comanda='expediata'")
    expediate = cursor.fetchone()["total"]
    conn.close()
    return {
        "total": total,
        "preluate": preluate,
        "in_pregatire": in_pregatire,
        "expediate": expediate
    }