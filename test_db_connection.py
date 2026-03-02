import pyodbc

dsn = r"DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=WebSiteScrape;Trusted_Connection=yes;TrustServerCertificate=yes;"

print(f"Testing connection with DSN: {dsn}")

try:
    conn = pyodbc.connect(dsn)
    print("✓ Connection successful!")
    cursor = conn.cursor()
    cursor.execute("SELECT @@VERSION")
    row = cursor.fetchone()
    print(f"SQL Server version: {row[0][:50]}...")
    conn.close()
except Exception as e:
    print(f"✗ Connection failed: {e}")
