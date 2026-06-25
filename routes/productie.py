from db import get_connection

def get_all_productie():
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("""
      SELECT rp.id, p.denumire, rp.data, rp.cantitate_realizata
                   FROM raporT_productie rp
                   JOIN produs p ON p.id= rp.id_produs
                   ORDER BY rp.data DESC
                   """)
    result=cursor.fetchall()
    conn.close()
    return result

def get_all_productie_filtrat(data_start='', data_end='', id_produs=''):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT rp.id, p.denumire, rp.data, rp.cantitate_realizata
        FROM raport_productie rp
        JOIN produs p ON p.id = rp.id_produs
        WHERE 1=1
    """
    params = []

    if data_start:
        query += " AND rp.data >= %s"
        params.append(data_start)

    if data_end:
        query += " AND rp.data <= %s"
        params.append(data_end)

    if id_produs:
        query += " AND rp.id_produs = %s"
        params.append(id_produs)

    query += " ORDER BY rp.data DESC"

    cursor.execute(query, params)
    result = cursor.fetchall()
    conn.close()
    return result

def add_productie(data):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    
    cursor.execute("""
        SELECT id_mp, cantitate_necesara
        FROM raport_cantitate
        WHERE id_produs = %s
    """, (data["id_produs"],))
    reteta = cursor.fetchall()

    erori = []
    for ingredient in reteta:
        consum = float(ingredient["cantitate_necesara"]) * int(data["cantitate_realizata"])
        cursor.execute("""
            SELECT denumire, stoc_actual, unitate_masura
            FROM materie_prima
            WHERE id = %s
        """, (ingredient["id_mp"],))
        mp = cursor.fetchone()

        if mp and float(mp["stoc_actual"]) < consum:
            erori.append(
                f"{mp['denumire']}: necesar {consum:.2f} {mp['unitate_masura']}, "
                f"disponibil {float(mp['stoc_actual']):.2f} {mp['unitate_masura']}"
            )

    if erori:
        conn.close()
        return {"eroare": "Stoc insuficient pentru materii prime:\n" + "\n".join(erori)}

   
    cursor.execute("""
        INSERT INTO raport_productie (id_produs, data, cantitate_realizata)
        VALUES (%s, %s, %s)
    """, (data["id_produs"], data["data"], data["cantitate_realizata"]))
    conn.commit()

    cursor.execute("""
        UPDATE produs
        SET stoc_actual = stoc_actual + %s
        WHERE id = %s
    """, (data["cantitate_realizata"], data["id_produs"]))
    conn.commit()

    for ingredient in reteta:
        consum = float(ingredient["cantitate_necesara"]) * int(data["cantitate_realizata"])
        cursor.execute("""
            UPDATE materie_prima
            SET stoc_actual = stoc_actual - %s
            WHERE id = %s
        """, (consum, ingredient["id_mp"]))
    conn.commit()
    conn.close()
    return {"succes": True}

def delete_productie(productie_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    
    cursor.execute("""
        SELECT id_produs, cantitate_realizata
        FROM raport_productie WHERE id = %s
    """, (productie_id,))
    inreg = cursor.fetchone()

    if inreg:
        
        cursor.execute("""
            UPDATE produs
            SET stoc_actual = stoc_actual - %s
            WHERE id = %s
        """, (inreg["cantitate_realizata"], inreg["id_produs"]))

       
        cursor.execute("""
            SELECT id_mp, cantitate_necesara
            FROM raport_cantitate WHERE id_produs = %s
        """, (inreg["id_produs"],))
        reteta = cursor.fetchall()

        for ingredient in reteta:
            consum = float(ingredient["cantitate_necesara"]) * int(inreg["cantitate_realizata"])
            cursor.execute("""
                UPDATE materie_prima
                SET stoc_actual = stoc_actual + %s
                WHERE id = %s
            """, (consum, ingredient["id_mp"]))

        conn.commit()

        
        cursor.execute("DELETE FROM raport_productie WHERE id = %s", (productie_id,))
        conn.commit()

    conn.close()

def get_statistici():
    """Statistici generale pentru dashboard"""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    
    cursor.execute("""
        SELECT COALESCE(SUM(cantitate_realizata), 0) AS total_luna
        FROM raport_productie
        WHERE data >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
    """)
    total_luna = cursor.fetchone()["total_luna"]

   
    cursor.execute("""
        SELECT p.denumire,
               COALESCE(SUM(rp.cantitate_realizata), 0) AS total
        FROM produs p
        LEFT JOIN raport_productie rp ON rp.id_produs = p.id
            AND rp.data >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY p.id, p.denumire
        ORDER BY total DESC
    """)
    pe_produs = cursor.fetchall()

    conn.close()
    return {
        "total_luna": int(total_luna),
        "pe_produs": pe_produs
    }
