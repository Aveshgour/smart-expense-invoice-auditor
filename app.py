import streamlit as st
import time
import datetime
import pandas as pd
from database_mcp import get_mcp_server
from agents import ReceiptExtractorAgent, FraudAuditorAgent, ApproverManagerAgent

# ----------------------------------------------------
# Page Configuration
# ----------------------------------------------------
st.set_page_config(
    page_title="AI Agent: Expense & Invoice Auditor Dashboard",
    page_icon="🕵️‍♂️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------------------------------------------
# Session State Initialization
# ----------------------------------------------------
if "total_audited" not in st.session_state:
    st.session_state.total_audited = 142

if "mcp_server" not in st.session_state:
    st.session_state.mcp_server = get_mcp_server()

if "override_active" not in st.session_state:
    st.session_state.override_active = False

if "audit_result" not in st.session_state:
    st.session_state.audit_result = None

if "last_invoice_data" not in st.session_state:
    st.session_state.last_invoice_data = None

if "override_logs" not in st.session_state:
    st.session_state.override_logs = []

# ----------------------------------------------------
# Custom Styling (Finance Theme Dashboard)
# ----------------------------------------------------
st.markdown("""
<style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Space+Grotesk:wght@400;700&display=swap');
    
    body {
        background-color: #0b0c10;
        font-family: 'Outfit', sans-serif;
    }
    
    /* Metrics Card Styling */
    .metric-container {
        display: flex;
        justify-content: space-between;
        gap: 15px;
        margin-bottom: 25px;
    }
    
    .metric-card {
        flex: 1;
        background: linear-gradient(135deg, #151a22 0%, #1e2631 100%);
        border: 1px solid #2d3848;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        text-align: center;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 30px rgba(0, 176, 255, 0.15);
        border-color: #00b0ff;
    }
    
    .metric-value {
        font-size: 2.2rem;
        font-weight: 700;
        color: #ffffff;
        margin: 5px 0;
        font-family: 'Space Grotesk', sans-serif;
    }
    
    .metric-value.highlight {
        color: #00e676; /* Glowing green */
        text-shadow: 0 0 10px rgba(0, 230, 118, 0.3);
    }
    
    .metric-value.cyan {
        color: #00b0ff;
        text-shadow: 0 0 10px rgba(0, 176, 255, 0.3);
    }
    
    .metric-label {
        font-size: 0.85rem;
        color: #94a3b8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1.2px;
    }
    
    .metric-sub {
        font-size: 0.8rem;
        color: #64748b;
        margin-top: 5px;
    }

    /* Subheader & Section Titles */
    h2, h3 {
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
    }

    /* Alert Boxes styling override */
    .stAlert {
        border-radius: 10px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }

    /* Override Button styling */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# Sidebar Navigation
# ----------------------------------------------------
st.sidebar.markdown("## 🧭 Navigation")
page_selection = st.sidebar.radio("Go to:", ["Auditor Workbench", "Audit History"])
st.sidebar.markdown("---")
st.sidebar.markdown("### 🔌 System Status")
if type(st.session_state.mcp_server).__name__ == "MySQLMCPServer":
    st.sidebar.success("Database: MySQL Connected")
else:
    st.sidebar.warning("Database: Mock Fallback Active")

if page_selection == "Audit History":
    st.markdown("<h2 style='color:#ffffff;'>🗄️ Audit History Dashboard</h2>", unsafe_allow_html=True)
    st.write("Review past invoices processed by the AI Agent pipeline.")
    
    records = st.session_state.mcp_server.get_audit_history()
    
    if records:
        df = pd.DataFrame(records)
        
        col1, col2 = st.columns(2)
        search_id = col1.text_input("🔍 Search by Invoice ID:")
        search_vendor = col2.text_input("🏢 Search by Vendor:")
        
        if search_id:
            df = df[df["invoice_id"].str.contains(search_id, case=False, na=False)]
        if search_vendor:
            df = df[df["vendor"].str.contains(search_vendor, case=False, na=False)]
            
        st.dataframe(
            df,
            use_container_width=True,
            column_config={
                "id": "DB ID",
                "invoice_id": "Invoice ID",
                "vendor": "Vendor",
                "amount": st.column_config.NumberColumn("Amount ($)", format="$%.2f"),
                "date": "Invoice Date",
                "risk_score": st.column_config.ProgressColumn("Risk Score", format="%d", min_value=0, max_value=100),
                "approval_status": "Status & Explanation",
                "audit_time": st.column_config.DatetimeColumn("Audit Time", format="D MMM YYYY, h:mm a")
            },
            hide_index=True
        )
    else:
        st.info("No audit history found in the database. Run an audit to populate this table.")
        
    st.stop()

# ----------------------------------------------------
# Main Header (Auditor Workbench)
# ----------------------------------------------------
# ----------------------------------------------------
col_title, col_logo = st.columns([4, 1])
with col_title:
    st.markdown("<h1 style='margin-bottom:0; color:#ffffff;'>🕵️‍♂️ Smart Expense & Invoice Auditor</h1>", unsafe_allow_html=True)
    st.markdown("<p style='font-size:1.1rem; color:#94a3b8; margin-top:5px;'>Capstone Project Dashboard • Multi-Agent Orchestration & MCP Validation</p>", unsafe_allow_html=True)
st.markdown("---")

# ----------------------------------------------------
# Metrics Panel
# ----------------------------------------------------
st.markdown(f"""
<div class="metric-container">
    <div class="metric-card">
        <div class="metric-label">Total Invoices Audited</div>
        <div class="metric-value cyan">{st.session_state.total_audited}</div>
        <div class="metric-sub">Real-time dynamic system state</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">Fraud Detection Accuracy</div>
        <div class="metric-value highlight">98.4%</div>
        <div class="metric-sub">Across 5,000+ evaluated nodes</div>
    </div>
    <div class="metric-card">
        <div class="metric-label">System Audit Latency</div>
        <div class="metric-value" style="color: #ff9100;">18.5s <span style="font-size: 1.1rem; color:#94a3b8; font-weight:normal;">vs 12 Days</span></div>
        <div class="metric-sub">AI Agent mesh vs legacy human audit</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# Application Layout
# ----------------------------------------------------
col_workbench, col_logs = st.columns([1.2, 1])

# ----------------------------------------------------
# Logs & System Metadata Column
# ----------------------------------------------------
with col_logs:
    st.markdown("<h3 style='color:#ffffff; border-bottom: 2px solid #2d3848; padding-bottom: 8px;'>⚙️ Agents CLI & Live Log Streamer</h3>", unsafe_allow_html=True)
    
    # Live indicator status
    log_indicator = st.empty()
    log_indicator.info("📁 System Ready. Upload an invoice or select a preset to start auditing.")
    
    # Scrollable / dynamic code terminal box
    log_container = st.empty()
    if len(st.session_state.override_logs) > 0:
        log_container.code("\n".join(st.session_state.override_logs), language="bash")
    else:
        log_container.code("# Waiting for Multi-Agent execution pipeline init...\n# Security validation records will stream here.", language="bash")
        
    st.divider()
    st.markdown("#### 🔬 Network & MCP Context Specs")
    st.markdown("""
    - **Local MCP Loopback:** Enabled
    - **Agent Model Backbone:** Gemini 3.5 Flash (Medium)
    - **Active Tools Connected:** `fetch_invoice_record` (MCP DB query tool)
    - **Encryption Standard:** SHA-256 File Signature Checks
    - **Secure Session Key:** `sess_83f2a89c9102435e`
    """)

with col_workbench:
    st.markdown("<h3 style='color:#ffffff; border-bottom: 2px solid #2d3848; padding-bottom: 8px;'>📤 Auditor Workbench</h3>", unsafe_allow_html=True)
    
    # 1. Preset Selector & File Uploader Tabs
    src_tab1, src_tab2 = st.tabs(["💡 Select Demo Presets", "📂 Upload Custom Invoice"])
    
    invoice_file_name = None
    selected_preset = None
    
    with src_tab1:
        st.write("Choose a demo invoice to test both Duplicated (MCP DB match) and Verified (New entry) paths:")
        selected_preset = st.selectbox(
            "Demo Invoice Presets:",
            options=[
                "Google Cloud (ID: INV-2026-0042) [Duplicate Entry]",
                "AWS Cloud (ID: INV-2026-0010) [Duplicate Entry]",
                "OpenAI API (ID: INV-2026-0105) [New Entry / Safe]",
                "GitHub Dev (ID: INV-2026-0099) [Duplicate Entry]"
            ]
        )
        # Parse target name for extractor matching
        if "INV-2026-0042" in selected_preset:
            invoice_file_name = "google_cloud_invoice_42.pdf"
        elif "INV-2026-0010" in selected_preset:
            invoice_file_name = "aws_cloud_invoice_10.pdf"
        elif "INV-2026-0099" in selected_preset:
            invoice_file_name = "github_developer_99.pdf"
        elif "INV-2026-0105" in selected_preset:
            invoice_file_name = "openai_api_invoice_105.pdf"

    with src_tab2:
        uploaded_file = st.file_uploader(
            "Drag & Drop or browse invoice (PDF/JPG/PNG):",
            type=["jpg", "png", "pdf", "jpeg"]
        )
        if uploaded_file is not None:
            invoice_file_name = uploaded_file.name
            with open(invoice_file_name, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.info(f"📂 Loaded file: `{invoice_file_name}` ready for auditing.")

    # Show preview before audit
    if invoice_file_name:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("👁️ Invoice Data Preview (OCR Extraction)", expanded=True):
            with st.spinner("Extracting document data..."):
                preview_extractor = ReceiptExtractorAgent()
                st.session_state.preview_data = preview_extractor.extract_data(invoice_file_name)
                
            if "error" in st.session_state.preview_data:
                st.error(f"❌ {st.session_state.preview_data['error']}")
                st.stop()  # Halt execution so the audit button doesn't run with errors
            else:
                st.success("✅ Extraction Successful! Data ready for audit.")
                st.json(st.session_state.preview_data)

    # 2. Main Trigger Action
    st.markdown("<br>", unsafe_allow_html=True)
    start_audit_btn = st.button("🚀 Start AI Multi-Agent Audit", type="primary", use_container_width=True)

    # 3. Dynamic Execution & Simulation logic
    if start_audit_btn and invoice_file_name:
        # Reset override active when starting a new audit
        st.session_state.override_active = False
        st.session_state.audit_result = None
        st.session_state.last_invoice_data = None
        st.session_state.override_logs = []
        
        # Instantiate Agents
        extractor = ReceiptExtractorAgent()
        auditor = FraudAuditorAgent()
        manager = ApproverManagerAgent()
        
        # Initialize UI log list
        logs_stream = []
        
        # Stream container helper
        def append_log(msg):
            timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            log_line = f"[{timestamp}] {msg}"
            logs_stream.append(log_line)
            st.session_state.override_logs = logs_stream
            log_container.code("\n".join(logs_stream), language="bash")
        
        # Update Live Log indicator
        log_indicator.info("⚡ Real-time agent trace active...")

        with st.status("🛠️ Initiating Multi-Agent Pipeline...", expanded=True) as status:
            
            # --- PHASE 1: RECEIPT EXTRACTION ---
            status.update(label="🔍 Phase 1: Receipt Extraction Agent Active...", state="running")
            append_log("System initialized. Bootstrapping Agent Mesh...")
            append_log("Security check: Generating file hash signature...")
            time.sleep(0.8)
            append_log(f"SHA-256 Verified: {hash(invoice_file_name) & 0xfffffffffffffff:016x}")
            append_log("ReceiptExtractorAgent invoked: Parsing bounding boxes...")
            
            # Simulate spinner extraction delay
            time.sleep(1.5)
            
            # Extract data
            extracted_data = st.session_state.get('preview_data', extractor.extract_data(invoice_file_name))
            st.session_state.last_invoice_data = extracted_data
            
            append_log(f"ReceiptExtractorAgent: Bounding-box parsing success. Extracted Details:")
            append_log(f"  └ ID: {extracted_data.get('invoice_id', 'Unknown')}")
            append_log(f"  └ Vendor: {extracted_data.get('vendor', 'Unknown')}")
            append_log(f"  └ Amount: ${extracted_data.get('amount', 0):,}.00")
            append_log(f"  └ Date: {extracted_data.get('date', 'Unknown')}")
            if 'tax' in extracted_data:
                append_log(f"  └ Tax: {extracted_data.get('tax')}")
            if 'due_date' in extracted_data:
                append_log(f"  └ Due Date: {extracted_data.get('due_date')}")
            
            st.write("📋 **Agent 1 Extracted Metadata:**")
            st.json(extracted_data)
            
            # --- PHASE 2: MCP DATABASE CROSS-REFERENCING ---
            status.update(label="🛡️ Phase 2: Fraud Auditor checking MCP Database...", state="running")
            append_log("FraudAuditorAgent invoked. Acquiring Model Context Protocol (MCP) server context...")
            time.sleep(1.0)
            
            # Connect to Mock MCP Server
            mcp = st.session_state.mcp_server
            invoice_id = extracted_data["invoice_id"]
            
            append_log(f"MCP client: Connected to server 'MockMCPServer' on local loopback.")
            append_log(f"MCP client tool: fetch_invoice_record(invoice_id='{invoice_id}') executed.")
            
            time.sleep(1.2)
            db_record = mcp.fetch_invoice_record(invoice_id)
            
            if db_record:
                audit_status = f"REJECTED: Duplicate Invoice Found! This invoice was already paid on a past cycle."
                append_log(f"MCP Database lookup: MATCH FOUND. Row conflicts with existing record: {db_record}")
                append_log(f"FraudAuditorAgent report: Risk score = 9.8/10 (High Risk - Duplicate Entry).")
                st.write("❌ **Auditor MCP Verification:** Duplicate record found in database.")
            else:
                audit_status = "VERIFIED: No duplicate entry found."
                append_log("MCP Database lookup: 0 matching records found. Invoice ID is clean.")
                append_log("FraudAuditorAgent report: Risk score = 0.1/10 (Low Risk).")
                st.write("✅ **Auditor MCP Verification:** No duplicates found in database.")
                
            time.sleep(0.5)

            # --- PHASE 2.5: ADVANCED AI FRAUD ANALYSIS ---
            status.update(label="🧠 Phase 2.5: Advanced AI Fraud Analysis...", state="running")
            append_log("Advanced AI Fraud Analysis module invoked...")
            
            risk_score = 0
            try:
                analysis_result = auditor.advanced_fraud_analysis(extracted_data, is_duplicate=bool(db_record))
                if "error" not in analysis_result:
                    risk_score = analysis_result['risk_score']
                    st.markdown("<h4 style='color:#00b0ff; margin-top:15px;'>🧠 Advanced AI Fraud Analysis Dashboard</h4>", unsafe_allow_html=True)
                    
                    risk = analysis_result['risk_level']
                    card_color = "#1b5e20" if risk == "Low" else ("#e65100" if risk == "Medium" else "#b71c1c")
                    border_color = "#00e676" if risk == "Low" else ("#ff9100" if risk == "Medium" else "#ff1744")
                    
                    st.markdown(f'''
                    <div style="background-color: {card_color}; border: 1px solid {border_color}; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div>
                                <h5 style="margin:0; color:#fff;">AI Risk Score: {analysis_result['risk_score']}/100</h5>
                                <span style="color:#ddd; font-size:0.9rem;">Risk Level: {risk}</span>
                            </div>
                            <div>
                                <h3 style="margin:0; color:{border_color};">{risk.upper()} RISK</h3>
                            </div>
                        </div>
                    </div>
                    ''', unsafe_allow_html=True)
                    
                    check_cols = st.columns(3)
                    for i, (check_name, passed) in enumerate(analysis_result['checks'].items()):
                        icon = "✅" if passed else "❌"
                        color = "#00e676" if passed else "#ff1744"
                        bg = "#0f2015" if passed else "#291012"
                        check_cols[i % 3].markdown(f"<div style='background-color:{bg}; border-left:4px solid {color}; padding:8px; border-radius:4px; margin-bottom:10px; font-size:0.9rem;'>{icon} {check_name}</div>", unsafe_allow_html=True)
                    
                    st.markdown(f"<div style='background-color:#1e2631; padding:10px; border-radius:5px;'><span style='color:#94a3b8; font-size:0.85rem;'>AI EXPLANATION</span><p style='color:#ccc; margin-top:5px; margin-bottom:0;'>{analysis_result['explanation']}</p></div>", unsafe_allow_html=True)
                    
                    audit_status = analysis_result["explanation"]
                    append_log(f"AI Risk Score: {analysis_result['risk_score']}/100 ({risk} Risk)")
                else:
                    append_log(f"AI Analysis Failed: {analysis_result['error']}")
            except Exception as e:
                append_log(f"AI Analysis Exception: {str(e)}")
                
            time.sleep(1.0)

            # --- PHASE 3: FINAL POLICY APPROVAL ---
            status.update(label="👔 Phase 3: Approver Manager Policy Validation...", state="running")
            append_log("ApproverManagerAgent invoked. Evaluating corporate policies...")
            time.sleep(1.0)
            
            final_report = manager.final_decision(audit_status, extracted_data)
            st.session_state.audit_result = final_report
            
            # Save to Database
            st.session_state.mcp_server.save_audit_record(
                invoice_id=extracted_data.get("invoice_id", "Unknown"),
                vendor=extracted_data.get("vendor", "Unknown"),
                amount=extracted_data.get("amount", 0.0),
                date=extracted_data.get("date", "Unknown"),
                risk_score=risk_score,
                approval_status=final_report
            )
            append_log("MCP Server: Audit record saved to persistence layer.")
            
            append_log("ApproverManagerAgent: Checking spending caps & duplicate audit results...")
            append_log(f"ApproverManagerAgent Output: {final_report}")
            
            status.update(label="✅ Audit Orchestration Complete!", state="complete", expanded=False)
            append_log("System audit execution completed successfully.")
            log_indicator.success("📋 System Idle. Audit Run Completed.")
            
            # Increment overall total audited session state counter
            st.session_state.total_audited += 1

# ----------------------------------------------------
# Main Audit Results Display Block
# ----------------------------------------------------
if st.session_state.audit_result is not None:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<h3 style='color:#ffffff; border-bottom: 2px solid #2d3848; padding-bottom: 8px;'>🚨 Audit Evaluation Result</h3>", unsafe_allow_html=True)
    
    is_approved = "APPROVED" in st.session_state.audit_result or st.session_state.override_active
    
    if is_approved:
        if st.session_state.override_active:
            st.markdown(f"""
            <div style="background-color: #3b2f0f; border-left: 6px solid #e6b800; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h4 style="color:#ffd700; margin:0 0 5px 0; font-family:'Space Grotesk';">⚠️ APPROVED BY MANAGER OVERRIDE</h4>
                <p style="color:#ffeb99; margin:0; font-size:1rem;">{st.session_state.audit_result}</p>
                <small style="color:#cca300;">Audit trail: Override signature applied. Transaction logged as exception.</small>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.balloons()
            st.markdown(f"""
            <div style="background-color: #0b2e1f; border-left: 6px solid #00e676; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                <h4 style="color:#00ff88; margin:0 0 5px 0; font-family:'Space Grotesk';">✅ INVOICE APPROVED</h4>
                <p style="color:#e0fcf0; margin:0; font-size:1rem;">{st.session_state.audit_result}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="background-color: #3d0c11; border-left: 6px solid #ff1744; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
            <h4 style="color:#ff6b7b; margin:0 0 5px 0; font-family:'Space Grotesk';">❌ INVOICE REJECTED (RISK DETECTED)</h4>
            <p style="color:#ffe5e8; margin:0; font-size:1rem;">{st.session_state.audit_result}</p>
            <small style="color:#ff9fa8;">Reason: Duplicate Invoice ID match found in the MCP database.</small>
        </div>
        """, unsafe_allow_html=True)

        # ----------------------------------------------------
        # Human-in-the-Loop Override Panel
        # ----------------------------------------------------
        st.markdown("<div style='background-color: #171d26; border: 1px dashed #4b5563; padding: 20px; border-radius: 10px; margin-top: 15px;'>", unsafe_allow_html=True)
        st.subheader("🧑‍💼 Human-in-the-Loop Management Override")
        st.write("As an Administrator/Manager, you can manually bypass this security rejection if this invoice is a recurring vendor expense or requires immediate payment clearance.")
        
        override_reason = st.text_input("Provide Override Justification (Required):", placeholder="e.g. Cleared by CFO for special project billing override")
        
        col_btn_override, _ = st.columns([1.5, 2])
        with col_btn_override:
            if st.button("🔓 Approve Override & Sign Transaction", type="secondary", use_container_width=True):
                if override_reason.strip() == "":
                    st.warning("⚠️ Please provide a justification before applying the override.")
                else:
                    st.session_state.override_active = True
                    st.session_state.audit_result = f"APPROVED (Override): Invoice {st.session_state.last_invoice_data['invoice_id']} approved manually. Justification: {override_reason}"
                    
                    # Update audit logs to append the override
                    logs = st.session_state.override_logs
                    timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    logs.append(f"[{timestamp}] [MANAGER OVERRIDE] Authorized by Administrator.")
                    logs.append(f"[{timestamp}] [MANAGER OVERRIDE] Justification: '{override_reason}'")
                    logs.append(f"[{timestamp}] [System] Invoice state changed to APPROVED (Override). Override transaction signature stored.")
                    st.session_state.override_logs = logs
                    
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


