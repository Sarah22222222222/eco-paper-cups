import mysql.connector

def get_connection():
    return mysql.connector.connect(
       host="localhost",
       user="root",
       password="sarah2004",
       database="firma_pahare",
       charset='utf8mb4',
       collation='utf8mb4_general_ci'
       
    )
    