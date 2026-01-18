import sqlite3

# Caminho para o seu banco
conn = sqlite3.connect("C:\\LoungeCashBot\\loungecash.db")
cursor = conn.cursor()

# Adiciona a coluna ultimo_resgate se não existir
try:
    cursor.execute("ALTER TABLE users ADD COLUMN ultimo_resgate TEXT;")
    print("Coluna 'ultimo_resgate' adicionada com sucesso!")
except Exception as e:
    print("A coluna já existe ou ocorreu um erro:", e)

conn.commit()
conn.close()
