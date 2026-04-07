"""
Create a sample knowledge base for testing
"""

import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.config import settings


def create_sample_kb():
    """Create sample knowledge base with 10 cases"""
    
    # Sample data
    sample_cases = [
        {
            "case_id": "RIG-2024-00001",
            "problem_type": "h/w bug",
            "problem_subtype": "ARINC 429",
            "setup_environment": "RIG 2",
            "reported_by": "Tech-001",
            "reporting_team": "Hardware Team",
            "reported_date": "15-01-2024",
            "observation": "Bus 3 signal flickering intermittently on ARINC 429",
            "actual_bug": "Termination resistor value incorrect (should be 78Ω)",
            "solution": "Replaced with correct 78-ohm termination resistor. Tested for 48 hours, no errors.",
            "status": "resolved",
            "resolved_date": "16-01-2024",
            "year": 2024
        },
        {
            "case_id": "RIG-2024-00002",
            "problem_type": "s/w bug",
            "problem_subtype": "Configuration",
            "setup_environment": "RIG 1",
            "reported_by": "Tech-002",
            "reporting_team": "Software Team",
            "reported_date": "20-01-2024",
            "observation": "System crashes after configuration load",
            "actual_bug": "Memory leak in configuration parser",
            "solution": "Updated parser to properly free allocated memory",
            "status": "resolved",
            "resolved_date": "22-01-2024",
            "year": 2024
        },
        {
            "case_id": "RIG-2025-00003",
            "problem_type": "h/w bug",
            "problem_subtype": "Power Supply",
            "setup_environment": "RIG 3",
            "reported_by": "Tech-003",
            "reporting_team": "Hardware Team",
            "reported_date": "05-02-2025",
            "observation": "Intermittent power loss on 5V rail",
            "actual_bug": "Faulty capacitor on power supply board",
            "solution": "Replaced capacitor C15 (1000µF). Voltage now stable.",
            "status": "resolved",
            "resolved_date": "06-02-2025",
            "year": 2025
        },
        {
            "case_id": "RIG-2025-00004",
            "problem_type": "common flaws",
            "problem_subtype": "Connector",
            "setup_environment": "RIG 2",
            "reported_by": "Tech-001",
            "reporting_team": "Hardware Team",
            "reported_date": "10-03-2025",
            "observation": "Loose connection on J5 connector causing intermittent failures",
            "actual_bug": "Connector not properly seated",
            "solution": "Re-seated connector and applied proper torque. Added thread locker.",
            "status": "resolved",
            "resolved_date": "10-03-2025",
            "year": 2025
        },
        {
            "case_id": "RIG-2025-00005",
            "problem_type": "h/w bug",
            "problem_subtype": "MIL-STD-1553",
            "setup_environment": "RIG 1",
            "reported_by": "Tech-004",
            "reporting_team": "Integration Team",
            "reported_date": "15-04-2025",
            "observation": "1553 bus shows parity errors",
            "actual_bug": "Incorrect transformer coupling on bus controller",
            "solution": "Replaced transformer with correct specification part",
            "status": "resolved",
            "resolved_date": "17-04-2025",
            "year": 2025
        },
        {
            "case_id": "RIG-2026-00006",
            "problem_type": "s/w bug",
            "problem_subtype": "Driver",
            "setup_environment": "RIG 2",
            "reported_by": "Tech-005",
            "reporting_team": "Software Team",
            "reported_date": "01-01-2026",
            "observation": "Ethernet driver crashes under high load",
            "actual_bug": "Buffer overflow in receive path",
            "solution": "Increased buffer size and added bounds checking",
            "status": "resolved",
            "resolved_date": "03-01-2026",
            "year": 2026
        },
        {
            "case_id": "RIG-2026-00007",
            "problem_type": "h/w bug",
            "problem_subtype": "Signal Integrity",
            "setup_environment": "RIG 3",
            "reported_by": "Tech-006",
            "reporting_team": "Hardware Team",
            "reported_date": "15-02-2026",
            "observation": "Digital signals showing ringing and overshoot",
            "actual_bug": "Missing series termination resistors on clock lines",
            "solution": "Added 33Ω series resistors on all clock outputs",
            "status": "resolved",
            "resolved_date": "16-02-2026",
            "year": 2026
        },
        {
            "case_id": "RIG-2026-00008",
            "problem_type": "common flaws",
            "problem_subtype": "Grounding",
            "setup_environment": "RIG 1",
            "reported_by": "Tech-001",
            "reporting_team": "Hardware Team",
            "reported_date": "20-02-2026",
            "observation": "Intermittent communication errors",
            "actual_bug": "Poor ground connection causing noise",
            "solution": "Cleaned ground connections and added star ground point",
            "status": "resolved",
            "resolved_date": "21-02-2026",
            "year": 2026
        },
        {
            "case_id": "RIG-2026-00009",
            "problem_type": "s/w bug",
            "problem_subtype": "Timing",
            "setup_environment": "RIG 2",
            "reported_by": "Tech-007",
            "reporting_team": "Software Team",
            "reported_date": "01-03-2026",
            "observation": "Watchdog timeout during initialization",
            "actual_bug": "Initialization sequence taking too long",
            "solution": "Optimized init sequence and increased watchdog timeout",
            "status": "resolved",
            "resolved_date": "02-03-2026",
            "year": 2026
        },
        {
            "case_id": "RIG-2026-00010",
            "problem_type": "h/w bug",
            "problem_subtype": "Temperature",
            "setup_environment": "RIG 3",
            "reported_by": "Tech-008",
            "reporting_team": "Integration Team",
            "reported_date": "05-03-2026",
            "observation": "Component failures at high temperature",
            "actual_bug": "Inadequate cooling airflow",
            "solution": "Added additional cooling fan and heat sinks",
            "status": "resolved",
            "resolved_date": "07-03-2026",
            "year": 2026
        }
    ]
    
    # Create DataFrame
    df = pd.DataFrame(sample_cases)
    
    # Ensure directory exists
    kb_dir = Path(settings.KNOWLEDGE_BASE_PATH).parent
    kb_dir.mkdir(parents=True, exist_ok=True)
    
    # Save to Excel
    output_path = settings.KNOWLEDGE_BASE_PATH
    df.to_excel(output_path, index=False)
    
    print(f"✅ Created sample knowledge base at: {output_path}")
    print(f"📊 Contains {len(sample_cases)} sample fault cases")
    print("\nNow you can run: docker exec rig_backend_dev python scripts/ingest_knowledge_base.py")


if __name__ == "__main__":
    create_sample_kb()