import mysql.connector

try:
    conexiune=mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="firma_pahare",
        charset='utf8mb4',
        collation='utf8mb4_general_ci'
    )

    if conexiune.is_connected():
      print("S-a realizat conexiunea cu succes!")

    cursor=conexiune.cursor()
    cursor.execute("SELECT denumire, stoc_actual FROM produs")

    rezultate=cursor.fetchall()
    print("\n Stocul actual de produse:")
    for rand in rezultate:
        print(f"Produs: {rand[0]} | Stoc: {rand[1]}")

except mysql.connector.Error as eroare:
    print(f" Eroare la conectare: {eroare}")

finally:
    if 'conexiune' in locals() and conexiune.is_connected():
        cursor.close()
        conexiune.close()
        print("\n Conexiunea a fost închisă.")