# main.py
# Saare agents aur MCP Server ko ek sath chalane ke liye main file

from mcp_server import MockMCPServer
from agents import ReceiptExtractorAgent, FraudAuditorAgent, ApproverManagerAgent

def main():
    print("=== Smart Expense & Invoice Auditor System Started ===\n")
    
    # 1. Sabse pehle MCP Server (Database) ko start karenge
    mcp_server = MockMCPServer()
    print("-" * 50)
    
    # 2. Saare AI Agents ko initialize (taiwar) karenge
    extractor = ReceiptExtractorAgent()
    auditor = FraudAuditorAgent()
    manager = ApproverManagerAgent()
    print("-" * 50)
    
    # 3. Ek dummy invoice file process karenge
    fake_invoice_path = "user_uploads/invoice_4042.jpg"
    
    # Step A: Extractor agent bill se data nikalega
    extracted_data = extractor.extract_data(fake_invoice_path)
    print(f"Extracted Data: {extracted_data}\n")
    
    # Step B: Auditor agent MCP Server se check karega ki yeh double entry toh nahi hai
    print("[System]: Sending data to Fraud Auditor...")
    invoice_id = extracted_data["invoice_id"]
    db_record = mcp_server.fetch_invoice_record(invoice_id)
    
    if db_record:
        # Agar invoice database mein pehle se hai, toh yeh duplicate hai!
        audit_status = "REJECTED: Duplicate Invoice Found in MCP Database!"
    else:
        audit_status = "VERIFIED: No duplicate entry found."
        
    print(f"Audit Status: {audit_status}\n")
    
    # Step C: Manager agent final decision dega
    final_report = manager.final_decision(audit_status, extracted_data)
    
    print("-" * 50)
    print("=== FINAL SYSTEM REPORT ===")
    print(final_report)
    print("===========================")

if __name__ == "__main__":
    main()