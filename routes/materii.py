from db import get_connection

def get_all_materii():
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("SELECT *FROM materie_prima")
    result=cursor.fetchall()
    conn.close()
    return result

def get_materii_sub_stoc_critic():
    conn=get_connection()
    cursor=conn.cursor(dictionary=True)
    cursor.execute("""
                   SELECT * FROM materie_prima
                   WHERE stoc_actual<stoc_critic
                   """)
    result=cursor.fetchall()
    conn.close()
    return result

def add_materiale(data):
    conn=get_connection()
    cursor=conn.curosr()
    cursor.execute(
        """INSERT INTO materie_prima(denumire, unitate_masura, stoc_actual, stoc_critic)
        VALUES (%s, %s, %s, %s)
""",
(data["denumire"],data["unitate_masura"]),data.get("stoc_actual", 0), data["stoc_critic"]

    )
    conn.commit()
    new_id=cursor.lastrowid
    conn.close()
    return{"id":new_id}

def update_materie(materie_id, data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE materie_prima
        SET denumire=%s, unitate_masura=%s, stoc_actual=%s, stoc_critic=%s
        WHERE id=%s
    """, (
        data["denumire"],
        data["unitate_masura"],
        float(data.get("stoc_actual", 0) or 0),
        float(data.get("stoc_critic", 0) or 0),
        materie_id
    ))
    conn.commit()
    conn.close()

def delete_materie(materie_id):
        conn=get_connection()
        cursor=conn.cursor()
        cursor.execute("DELETE FROM materie_prima WHERE id=%s", (materie_id,))
        conn.commit()
        conn.close()


def calculeaza_punct_recomanda():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    
    cursor.execute("SELECT * FROM materie_prima")
    materii = cursor.fetchall()

    rezultate = []
    for m in materii:

        cursor.execute("""
            SELECT f.timp_livrare 
            FROM furnizor f
            JOIN furnizare_materie fm ON fm.id_furnizor = f.id
            WHERE fm.id_mp = %s
            LIMIT 1
        """, (m["id"],))
        furnizor_row = cursor.fetchone()
        timp_livrare = float(furnizor_row["timp_livrare"]) if furnizor_row else 0

        cursor.execute("""
            SELECT COALESCE(SUM(rp.cantitate_realizata * rc.cantitate_necesara), 0) AS consum_total
            FROM raport_productie rp
            JOIN raport_cantitate rc ON rc.id_produs = rp.id_produs
            WHERE rc.id_mp = %s
            AND rp.data >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, (m["id"],))
        consum_row = cursor.fetchone()
        consum_total = float(consum_row["consum_total"]) if consum_row else 0

        cerere_zilnica = consum_total / 30
        stoc_siguranta = cerere_zilnica * 0.20
        punct_recomanda = (cerere_zilnica * timp_livrare) + stoc_siguranta
        necesita_recomanda = float(m["stoc_actual"]) <= punct_recomanda

        rezultate.append({
            "id": m["id"],
            "denumire": m["denumire"],
            "unitate_masura": m["unitate_masura"],
            "stoc_actual": round(float(m["stoc_actual"]), 2),
            "stoc_critic": round(float(m["stoc_critic"]), 2),
            "cerere_zilnica": round(cerere_zilnica, 2),
            "timp_livrare": timp_livrare,
            "stoc_siguranta": round(stoc_siguranta, 2),
            "punct_recomanda": round(punct_recomanda, 2),
            "necesita_recomanda": necesita_recomanda
        })

    conn.close()
    return rezultate
     