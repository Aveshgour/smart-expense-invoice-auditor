import mysql.connector
from mysql.connector import Error
from datetime import datetime

class MySQLMCPServer:
    def __init__(self, host='localhost', user='root', password='', database='ai_auditor_db'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.conn = None
        self._initialize_db()

    def _initialize_db(self):
        try:
            # Connect to server to create DB if not exists
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            cursor.close()
            conn.close()

            # Connect to the specific DB
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            
            self._create_tables()
            self._seed_invoices()
            print("[MCP Server]: MySQL Database initialized and connected.")
            
        except Error as e:
            print(f"[MCP Server]: MySQL connection failed - {e}")
            raise

    def _create_tables(self):
        cursor = self.conn.cursor()
        
        # 1. Users table (for future use)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                role VARCHAR(50) DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Invoices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INT AUTO_INCREMENT PRIMARY KEY,
                invoice_id VARCHAR(100) UNIQUE NOT NULL,
                vendor VARCHAR(255),
                amount DECIMAL(15, 2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. Audit History table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                invoice_id VARCHAR(100) NOT NULL,
                vendor VARCHAR(255),
                amount DECIMAL(15, 2),
                date VARCHAR(50),
                risk_score INT,
                approval_status VARCHAR(255),
                audit_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.commit()
        cursor.close()

    def _seed_invoices(self):
        # Seed initial data to simulate the Mock server database
        seed_data = [
            ("INV-2026-0010", 5000, "AWS"),
            ("INV-2026-0042", 15000, "Google Cloud"),
            ("INV-2026-0099", 1200, "GitHub")
        ]
        
        cursor = self.conn.cursor()
        for inv_id, amt, vend in seed_data:
            cursor.execute("SELECT invoice_id FROM invoices WHERE invoice_id = %s", (inv_id,))
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO invoices (invoice_id, amount, vendor) VALUES (%s, %s, %s)",
                    (inv_id, amt, vend)
                )
        self.conn.commit()
        cursor.close()

    def fetch_invoice_record(self, invoice_id: str) -> dict:
        print(f"[MCP Server]: Searching MySQL records for Invoice ID: {invoice_id}")
        if not self.conn or not self.conn.is_connected():
            return None
            
        cursor = self.conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM invoices WHERE invoice_id = %s", (invoice_id,))
        record = cursor.fetchone()
        cursor.close()
        return record
        
    def save_audit_record(self, invoice_id, vendor, amount, date, risk_score, approval_status):
        print(f"[MCP Server]: Saving audit record to MySQL: {invoice_id}")
        if not self.conn or not self.conn.is_connected():
            return False
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO audit_history 
                (invoice_id, vendor, amount, date, risk_score, approval_status) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (invoice_id, vendor, amount, date, risk_score, approval_status))
            self.conn.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"Error saving audit: {e}")
            return False

    def get_audit_history(self):
        if not self.conn or not self.conn.is_connected():
            return []
            
        cursor = self.conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM audit_history ORDER BY audit_time DESC")
        records = cursor.fetchall()
        cursor.close()
        return records


class MockMCPServer:
    def __init__(self):
        self.paid_invoices_db = [
            {"invoice_id": "INV-2026-0010", "amount": 5000, "vendor": "AWS"},
            {"invoice_id": "INV-2026-0042", "amount": 15000, "vendor": "Google Cloud"},
            {"invoice_id": "INV-2026-0099", "amount": 1200, "vendor": "GitHub"}
        ]
        self.audit_history = []
        print("[MCP Server]: Mock Database initialized and running.")

    def fetch_invoice_record(self, invoice_id: str) -> dict:
        print(f"[MCP Server]: Searching Mock records for Invoice ID: {invoice_id}")
        for record in self.paid_invoices_db:
            if record["invoice_id"] == invoice_id:
                return record
        return None
        
    def save_audit_record(self, invoice_id, vendor, amount, date, risk_score, approval_status):
        print(f"[MCP Server]: Saving audit record to Mock: {invoice_id}")
        self.audit_history.append({
            "invoice_id": invoice_id,
            "vendor": vendor,
            "amount": amount,
            "date": date,
            "risk_score": risk_score,
            "approval_status": approval_status,
            "audit_time": datetime.now()
        })
        return True
        
    def get_audit_history(self):
        # Return reversed to match DESC ordering
        return list(reversed(self.audit_history))


def get_mcp_server():
    """Factory function to attempt MySQL, and fallback to Mock on failure."""
    try:
        print("[MCP Init]: Attempting to connect to MySQL...")
        return MySQLMCPServer()
    except Exception as e:
        print(f"[MCP Init]: MySQL unavailable ({e}). Falling back to MockMCPServer.")
        return MockMCPServer()