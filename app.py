import os
import sqlite3
import datetime
import hashlib
from typing import List, Optional
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from pydantic import BaseModel, Field, field_validator, model_validator

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# =====================================================================
# CONFIGURATION & DESIGN
# =====================================================================
st.set_page_config(
    page_title="TransitOps - Centralized Fleet Operations Platform",
    page_icon="🚖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium stylesheet injector for Anti-Gravity / Zero-G theme
st.markdown(
    """
    <style>
        /* General App Background */
        .stApp {
            background: radial-gradient(circle at 50% 50%, #0d1224 0%, #05070f 100%) !important;
            color: #e2e8f0 !important;
        }
        
        /* High Contrast Text */
        h1, h2, h3, h4, h5, h6, p, label, .stMarkdown {
            color: #e2e8f0 !important;
        }
        
        /* Detached Floating Glass Capsule Sidebar - styled when expanded */
        section[data-testid="stSidebar"][data-collapsed="false"] {
            background: rgba(10, 15, 30, 0.6) !important;
            backdrop-filter: blur(25px) !important;
            -webkit-backdrop-filter: blur(25px) !important;
            border-radius: 24px !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            margin: 16px !important;
            height: calc(100vh - 32px) !important;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.3) !important;
            transition: all 0.3s ease !important;
        }
        
        /* Reset styles when collapsed so it doesn't leave a ghost outline or block clicks */
        section[data-testid="stSidebar"][data-collapsed="true"] {
            background: transparent !important;
            border: none !important;
            margin: 0 !important;
            box-shadow: none !important;
            backdrop-filter: none !important;
            -webkit-backdrop-filter: none !important;
            overflow: visible !important;
        }
        
        /* Sidebar Collapse/Reopen Toggle Button positioning and styling - only when expanded */
        section[data-testid="stSidebar"][data-collapsed="false"] div[data-testid="stSidebarCollapseButton"] {
            position: fixed !important;
            top: 24px !important;
            left: 24px !important;
            z-index: 999999 !important;
        }
        div[data-testid="stSidebarCollapseButton"] button {
            background: rgba(10, 15, 30, 0.8) !important;
            border: 1px solid rgba(0, 242, 254, 0.3) !important;
            color: #ffffff !important;
            border-radius: 50% !important;
            box-shadow: 0 0 15px rgba(0, 242, 254, 0.3) !important;
            transition: all 0.3s ease !important;
        }
        div[data-testid="stSidebarCollapseButton"] button:hover {
            background: rgba(0, 242, 254, 0.15) !important;
            border-color: rgba(0, 242, 254, 0.6) !important;
            box-shadow: 0 0 25px rgba(0, 242, 254, 0.5) !important;
        }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #a0aec0 !important;
        }
        
        /* Smooth Liquid Link Transitions in Sidebar */
        div[data-testid="stSidebarNav"] li a {
            transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) !important;
            border-radius: 12px !important;
            margin: 4px 8px !important;
        }
        div[data-testid="stSidebarNav"] li a:hover {
            transform: translateX(6px) scale(1.02) !important;
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #0088ff !important;
        }
        
        /* Weightless Metric Cards with Ambient Drift */
        @keyframes float-odd {
            0% { transform: translateY(0px); }
            50% { transform: translateY(-4px); }
            100% { transform: translateY(0px); }
        }
        @keyframes float-even {
            0% { transform: translateY(0px); }
            50% { transform: translateY(-2px); }
            100% { transform: translateY(0px); }
        }
        
        .metric-card {
            background: rgba(10, 20, 40, 0.4) !important;
            backdrop-filter: blur(25px) !important;
            -webkit-backdrop-filter: blur(25px) !important;
            border: 1px solid rgba(0, 242, 254, 0.3) !important;
            border-radius: 20px !important;
            padding: 24px !important;
            box-shadow: 0 0 20px rgba(0, 242, 254, 0.2), inset 0 0 10px rgba(0, 242, 254, 0.05) !important;
            transition: transform 0.6s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.6s ease, border-color 0.6s ease !important;
            margin-bottom: 20px;
        }
        
        div[data-testid="column"]:nth-child(odd) .metric-card {
            animation: float-odd 6s ease-in-out infinite;
        }
        div[data-testid="column"]:nth-child(even) .metric-card {
            animation: float-even 7s ease-in-out infinite;
            animation-delay: 1.5s;
        }
        
        /* 3D perspective spring hover effect */
        .metric-card:hover {
            animation-play-state: paused !important;
            transform: perspective(1000px) translateZ(30px) translateY(-10px) !important;
            box-shadow: 0 0 35px rgba(0, 242, 254, 0.5), inset 0 0 15px rgba(0, 242, 254, 0.1) !important;
            border-color: rgba(0, 242, 254, 0.7) !important;
        }
        
        .metric-title {
            font-size: 0.85rem;
            color: #a0aec0;
            text-transform: uppercase;
            font-weight: 700;
            letter-spacing: 1px;
            margin-bottom: 8px;
        }
        .metric-value {
            font-size: 2.2rem;
            color: #ffffff !important;
            font-weight: 800;
            text-shadow: 0 0 12px rgba(0, 242, 254, 0.7), 0 0 20px rgba(0, 242, 254, 0.3) !important;
        }
        
        /* Frosted Glass Forms and Controls */
        form, .stForm {
            background: rgba(255, 255, 255, 0.02) !important;
            backdrop-filter: blur(20px) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 20px !important;
            padding: 25px !important;
        }
        
        /* Futuristic Zero-G Touch & Glow Buttons */
        .stButton > button {
            background: rgba(255, 255, 255, 0.02) !important;
            backdrop-filter: blur(15px) !important;
            border: 1px solid rgba(255, 255, 255, 0.05) !important;
            color: #b2c0d2 !important;
            border-radius: 12px !important;
            padding: 12px 20px !important;
            font-weight: 600 !important;
            transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
        }
        .stButton > button:hover {
            background: rgba(0, 136, 255, 0.08) !important;
            border-color: rgba(0, 136, 255, 0.3) !important;
            box-shadow: 0 0 15px rgba(0, 136, 255, 0.15) !important;
            transform: translateY(-3px) scale(1.02) !important;
            color: #ffffff !important;
        }
        
        /* Inputs & Select Boxes */
        div[data-baseweb="input"], div[data-baseweb="select"], textarea {
            background-color: rgba(255, 255, 255, 0.04) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 12px !important;
            color: #ffffff !important;
        }
        
        /* Zero-Mass Fade-In for Data Rows and Tables */
        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(24px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        div[data-testid="stDataFrame"], .stTable, .element-container:has(form) {
            animation: fadeInUp 0.9s cubic-bezier(0.25, 1, 0.5, 1) both;
        }
        
        /* Status Badges */
        .badge {
            padding: 5px 12px;
            border-radius: 14px;
            font-size: 0.8rem;
            font-weight: 700;
            display: inline-block;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        .badge-available { background-color: rgba(25, 135, 84, 0.2); color: #2ec4b6; border: 1px solid rgba(46, 196, 182, 0.4); }
        .badge-ontrip { background-color: rgba(13, 110, 253, 0.2); color: #00b4d8; border: 1px solid rgba(0, 180, 216, 0.4); }
        .badge-inshop { background-color: rgba(255, 193, 7, 0.2); color: #ffca3a; border: 1px solid rgba(255, 202, 58, 0.4); }
        .badge-retired { background-color: rgba(220, 53, 69, 0.2); color: #ff595e; border: 1px solid rgba(255, 89, 94, 0.4); }
        .badge-suspended { background-color: rgba(220, 53, 69, 0.2); color: #ff595e; border: 1px solid rgba(255, 89, 94, 0.4); }
        .badge-offduty { background-color: rgba(108, 117, 125, 0.2); color: #9a8c98; border: 1px solid rgba(154, 140, 152, 0.4); }
        .badge-draft { background-color: rgba(108, 117, 125, 0.2); color: #9a8c98; border: 1px solid rgba(154, 140, 152, 0.4); }
        .badge-dispatched { background-color: rgba(255, 193, 7, 0.2); color: #ffca3a; border: 1px solid rgba(255, 202, 58, 0.4); }
        .badge-completed { background-color: rgba(25, 135, 84, 0.2); color: #2ec4b6; border: 1px solid rgba(46, 196, 182, 0.4); }
        .badge-cancelled { background-color: rgba(220, 53, 69, 0.2); color: #ff595e; border: 1px solid rgba(255, 89, 94, 0.4); }
        .badge-active { background-color: rgba(255, 193, 7, 0.2); color: #ffca3a; border: 1px solid rgba(255, 202, 58, 0.4); }
        .badge-closed { background-color: rgba(25, 135, 84, 0.2); color: #2ec4b6; border: 1px solid rgba(46, 196, 182, 0.4); }
        
        /* HIDE STREAMLIT DEPLOY BUTTON */
        div[data-testid="stDeployButton"],
        button[data-testid="stDeployButton"],
        .stDeployButton {
            display: none !important;
        }
        
        /* HIDE RADIO CIRCULAR INDICATORS & RE-STYLE SIDEBAR RADIO AS GLOW BUTTONS */
        div[data-testid="stRadio"] label > div > div > div:first-child,
        div[data-testid="stRadio"] label [data-testid="stMarker"],
        div[data-testid="stRadio"] label [class*="RadioDot"] {
            display: none !important;
        }
        div[data-testid="stRadio"] label {
            display: flex !important;
            align-items: center !important;
            background: rgba(10, 20, 40, 0.4) !important;
            border: 1px solid rgba(0, 242, 254, 0.15) !important;
            border-radius: 12px !important;
            padding: 12px 18px !important;
            margin-bottom: 8px !important;
            cursor: pointer !important;
            transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
            color: #b2c0d2 !important;
        }
        div[data-testid="stRadio"] label:hover {
            background: rgba(0, 242, 254, 0.08) !important;
            border-color: rgba(0, 242, 254, 0.5) !important;
            box-shadow: 0 0 15px rgba(0, 242, 254, 0.25) !important;
            transform: translateX(4px) !important;
            color: #ffffff !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            background: linear-gradient(135deg, rgba(0, 242, 254, 0.2) 0%, rgba(0, 242, 254, 0.04) 100%) !important;
            border-color: rgba(0, 242, 254, 0.7) !important;
            box-shadow: 0 0 25px rgba(0, 242, 254, 0.45) !important;
            font-weight: 700 !important;
            color: #ffffff !important;
        }

        /* RED GLOWING TOUCH SELECTOR FOR TRIPS ITEM */
        div[data-testid="stRadio"] label:has(input[value*="Trips"]):has(input:checked) {
            background: linear-gradient(135deg, rgba(255, 75, 75, 0.3) 0%, rgba(255, 75, 75, 0.05) 100%) !important;
            border-color: rgba(255, 75, 75, 0.9) !important;
            box-shadow: 0 0 35px rgba(255, 75, 75, 0.8), inset 0 0 15px rgba(255, 75, 75, 0.2) !important;
            color: #ffffff !important;
        }
        div[data-testid="stRadio"] label:has(input[value*="Trips"]):hover {
            background: rgba(255, 75, 75, 0.12) !important;
            border-color: rgba(255, 75, 75, 0.6) !important;
            box-shadow: 0 0 20px rgba(255, 75, 75, 0.3) !important;
            color: #ffffff !important;
        }
    </style>
    """,
    unsafe_allow_html=True
)

DB_FILE = "transitops.db"

# =====================================================================
# DATABASE INITIALIZATION & TRANSACTION MANAGEMENT
# =====================================================================
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def log_action(user_email: str, action: str):
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO AuditLogs (user_email, action, timestamp) VALUES (?, ?, ?)", (user_email, action, timestamp))
        conn.commit()
        conn.close()
    except Exception:
        pass

def generate_alerts():
    if not os.path.exists(DB_FILE):
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Driver License Expiry Alert (within 30 days of July 2026, i.e., between 2026-07-01 and 2026-07-31)
        cutoff = datetime.date(2026, 7, 1)
        cursor.execute("SELECT id, name, license_expiry FROM Drivers WHERE status != 'Suspended'")
        drivers = cursor.fetchall()
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for d in drivers:
            try:
                exp = datetime.datetime.strptime(d['license_expiry'], "%Y-%m-%d").date()
                days_left = (exp - cutoff).days
                if days_left < 0:
                    msg = f"Driver {d['name']}'s license has EXPIRED on {d['license_expiry']}!"
                    cursor.execute("SELECT COUNT(*) as cnt FROM Notifications WHERE message = ?", (msg,))
                    if cursor.fetchone()['cnt'] == 0:
                        cursor.execute("INSERT INTO Notifications (type, message, timestamp, is_read) VALUES ('Alert', ?, ?, 0)", (msg, now_str))
                elif days_left <= 30:
                    msg = f"Driver {d['name']}'s license is expiring soon on {d['license_expiry']} ({days_left} days left)!"
                    cursor.execute("SELECT COUNT(*) as cnt FROM Notifications WHERE message = ?", (msg,))
                    if cursor.fetchone()['cnt'] == 0:
                        cursor.execute("INSERT INTO Notifications (type, message, timestamp, is_read) VALUES ('Warning', ?, ?, 0)", (msg, now_str))
            except Exception:
                pass
                
        # 2. Vehicles Odometer Alert (exceeding 100,000 km requires service)
        cursor.execute("SELECT id, reg_number, odometer FROM Vehicles WHERE status != 'Retired'")
        vehicles = cursor.fetchall()
        for v in vehicles:
            if v['odometer'] > 100000:
                msg = f"Vehicle {v['reg_number']} has exceeded 100,000 km ({v['odometer']:.0f} km) and requires scheduled maintenance."
                cursor.execute("SELECT COUNT(*) as cnt FROM Notifications WHERE message = ?", (msg,))
                if cursor.fetchone()['cnt'] == 0:
                    cursor.execute("INSERT INTO Notifications (type, message, timestamp, is_read) VALUES ('Warning', ?, ?, 0)", (msg, now_str))
                    
        conn.commit()
        conn.close()
    except Exception:
        pass

def init_db():
    # Schema check for migration: if any of the new tables/columns are missing, reset DB
    recreate = False
    if os.path.exists(DB_FILE):
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("SELECT region_id FROM Vehicles LIMIT 1")
            cursor.execute("SELECT id FROM Regions LIMIT 1")
            cursor.execute("SELECT id FROM Revenue LIMIT 1")
            cursor.execute("SELECT id FROM Notifications LIMIT 1")
            cursor.execute("SELECT id FROM AuditLogs LIMIT 1")
            conn.close()
        except sqlite3.OperationalError:
            conn.close()
            recreate = True
            
        if recreate:
            try:
                os.remove(DB_FILE)
            except Exception:
                pass

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Regions Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Regions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );
    """)
    
    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('Fleet Manager', 'Driver', 'Safety Officer', 'Financial Analyst'))
    );
    """)
    
    # Vehicles Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Vehicles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reg_number TEXT UNIQUE NOT NULL,
        model TEXT NOT NULL,
        type TEXT NOT NULL,
        max_capacity_kg REAL NOT NULL,
        odometer REAL NOT NULL,
        acquisition_cost REAL NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Available', 'On Trip', 'In Shop', 'Retired')),
        region_id INTEGER,
        FOREIGN KEY(region_id) REFERENCES Regions(id)
    );
    """)
    
    # Drivers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Drivers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        name TEXT NOT NULL,
        license_number TEXT UNIQUE NOT NULL,
        license_category TEXT NOT NULL,
        license_expiry TEXT NOT NULL, -- YYYY-MM-DD
        contact TEXT NOT NULL,
        safety_score REAL NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Available', 'On Trip', 'Off Duty', 'Suspended')),
        region_id INTEGER,
        FOREIGN KEY(user_id) REFERENCES Users(id),
        FOREIGN KEY(region_id) REFERENCES Regions(id)
    );
    """)
    
    # Trips Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source TEXT NOT NULL,
        destination TEXT NOT NULL,
        vehicle_id INTEGER NOT NULL,
        driver_id INTEGER NOT NULL,
        cargo_weight REAL NOT NULL,
        planned_distance REAL NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Draft', 'Dispatched', 'Completed', 'Cancelled')),
        final_odometer REAL,
        fuel_consumed_liters REAL,
        revenue REAL DEFAULT 0.0,
        FOREIGN KEY(vehicle_id) REFERENCES Vehicles(id),
        FOREIGN KEY(driver_id) REFERENCES Drivers(id)
    );
    """)
    
    # Revenue Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Revenue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trip_id INTEGER UNIQUE,
        amount REAL NOT NULL,
        date TEXT NOT NULL,
        FOREIGN KEY(trip_id) REFERENCES Trips(id)
    );
    """)
    
    # MaintenanceLogs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS MaintenanceLogs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_id INTEGER NOT NULL,
        description TEXT NOT NULL,
        cost REAL NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Active', 'Closed')),
        date TEXT NOT NULL, -- YYYY-MM-DD
        FOREIGN KEY(vehicle_id) REFERENCES Vehicles(id)
    );
    """)
    
    # FuelLogs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS FuelLogs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_id INTEGER NOT NULL,
        liters REAL NOT NULL,
        cost REAL NOT NULL,
        date TEXT NOT NULL, -- YYYY-MM-DD
        FOREIGN KEY(vehicle_id) REFERENCES Vehicles(id)
    );
    """)
    
    # Notifications Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL CHECK(type IN ('Warning', 'Info', 'Alert')),
        message TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        is_read INTEGER DEFAULT 0
    );
    """)
    
    # AuditLogs Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS AuditLogs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT NOT NULL,
        action TEXT NOT NULL,
        timestamp TEXT NOT NULL
    );
    """)
    
    conn.commit()
    
    # Seed Data if empty
    cursor.execute("SELECT COUNT(*) as cnt FROM Vehicles")
    if cursor.fetchone()['cnt'] == 0:
        seed_data(conn)
        
    conn.close()
    generate_alerts()

def seed_data(conn):
    cursor = conn.cursor()
    pwd_hash = "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f"
    
    # Seed Regions
    cursor.executemany("INSERT INTO Regions (name) VALUES (?)", [
        ("North East",), ("West Coast",), ("Central",), ("South",)
    ])
    
    # Users
    cursor.executemany("""
    INSERT INTO Users (email, password_hash, role) VALUES (?, ?, ?)
    """, [
        ("manager@transitops.com", pwd_hash, "Fleet Manager"),
        ("safety@transitops.com", pwd_hash, "Safety Officer"),
        ("finance@transitops.com", pwd_hash, "Financial Analyst"),
        ("john@transitops.com", pwd_hash, "Driver"),
        ("jane@transitops.com", pwd_hash, "Driver"),
        ("bob@transitops.com", pwd_hash, "Driver")
    ])
    
    # Get user IDs for drivers
    cursor.execute("SELECT id, email FROM Users WHERE role = 'Driver'")
    user_map = {row['email']: row['id'] for row in cursor.fetchall()}
    
    # Vehicles (region_id 1: North East, 2: West Coast, 3: Central)
    cursor.executemany("""
    INSERT INTO Vehicles (reg_number, model, type, max_capacity_kg, odometer, acquisition_cost, status, region_id)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        ("TR-1001", "Volvo FH16 Heavy Duty", "Semi-Truck", 25000.0, 120500.0, 150000.0, "Available", 1),
        ("TR-1002", "Scania V8 Streamline", "Semi-Truck", 26000.0, 85200.0, 165000.0, "Available", 2),
        ("TR-1003", "Isuzu NPR Cargo", "Box Truck", 8000.0, 43100.0, 55000.0, "Available", 3)
    ])
    
    # Drivers (license_expiry must be past July 2026 to be dispatchable)
    cursor.executemany("""
    INSERT INTO Drivers (user_id, name, license_number, license_category, license_expiry, contact, safety_score, status, region_id)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (user_map["john@transitops.com"], "John Doe", "DL-987654321", "Heavy Combination", "2027-08-15", "+1-555-0101", 95.0, "Available", 1),
        (user_map["jane@transitops.com"], "Jane Smith", "DL-567890123", "Heavy Combination", "2028-12-01", "+1-555-0102", 98.0, "Available", 2),
        (user_map["bob@transitops.com"], "Bob Johnson", "DL-112233445", "Medium Rigid", "2026-05-10", "+1-555-0103", 82.0, "Available", 3) # Expired (July 2026)
    ])
    
    # Historical Completed Trip
    cursor.execute("""
    INSERT INTO Trips (source, destination, vehicle_id, driver_id, cargo_weight, planned_distance, status, final_odometer, fuel_consumed_liters, revenue)
    VALUES ('Warehouse A', 'Distribution Hub B', 1, 1, 15000.0, 450.0, 'Completed', 120950.0, 135.0, 1200.0)
    """)
    
    # Seed Revenue
    cursor.execute("INSERT INTO Revenue (trip_id, amount, date) VALUES (1, 1200.0, '2026-06-25')")
    
    # Maintenance records
    cursor.executemany("""
    INSERT INTO MaintenanceLogs (vehicle_id, description, cost, status, date)
    VALUES (?, ?, ?, ?, ?)
    """, [
        (1, "Scheduled Engine Tuning & Oil Change", 850.0, "Closed", "2026-06-15"),
        (2, "Brake Pad Replacement", 620.0, "Closed", "2026-07-02")
    ])
    
    # Fuel records
    cursor.executemany("""
    INSERT INTO FuelLogs (vehicle_id, liters, cost, date)
    VALUES (?, ?, ?, ?)
    """, [
        (1, 150.0, 225.0, "2026-06-14"),
        (1, 135.0, 202.5, "2026-06-25"),
        (2, 200.0, 310.0, "2026-07-01")
    ])
    
    # Audit Logs
    cursor.executemany("""
    INSERT INTO AuditLogs (user_email, action, timestamp)
    VALUES (?, ?, ?)
    """, [
        ("system", "System database initialized and seeded.", "2026-07-12 10:00:00")
    ])
    
    # Notifications
    cursor.executemany("""
    INSERT INTO Notifications (type, message, timestamp, is_read)
    VALUES (?, ?, ?, ?)
    """, [
        ("Info", "Welcome to TransitOps! System is online.", "2026-07-12 10:00:00", 0)
    ])
    
    conn.commit()

# Initialize DB on start
init_db()

# =====================================================================
# PYDANTIC VALIDATION MODELS
# =====================================================================
class VehicleValidator(BaseModel):
    reg_number: str = Field(..., min_length=3, max_length=20)
    model: str = Field(..., min_length=2)
    type: str = Field(..., min_length=2)
    max_capacity_kg: float = Field(..., gt=0)
    odometer: float = Field(..., ge=0)
    acquisition_cost: float = Field(..., gt=0)
    status: str
    region_id: Optional[int] = None

    @field_validator('reg_number')
    @classmethod
    def clean_reg(cls, v: str) -> str:
        return v.strip().upper()

class DriverValidator(BaseModel):
    name: str = Field(..., min_length=2)
    license_number: str = Field(..., min_length=5)
    license_category: str = Field(..., min_length=1)
    license_expiry: str # YYYY-MM-DD
    contact: str = Field(..., min_length=5)
    safety_score: float = Field(..., ge=0, le=100)
    status: str
    region_id: Optional[int] = None

    @field_validator('license_expiry')
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        try:
            datetime.datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("License Expiry must be in YYYY-MM-DD format")
        return v

class TripValidator(BaseModel):
    source: str = Field(..., min_length=2)
    destination: str = Field(..., min_length=2)
    vehicle_id: int
    driver_id: int
    cargo_weight: float = Field(..., gt=0)
    planned_distance: float = Field(..., gt=0)
    status: str
    revenue: float = Field(0.0, ge=0)

class MaintenanceLogValidator(BaseModel):
    vehicle_id: int
    description: str = Field(..., min_length=5)
    cost: float = Field(..., ge=0)
    status: str
    date: str

    @field_validator('date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        try:
            datetime.datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

class FuelLogValidator(BaseModel):
    vehicle_id: int
    liters: float = Field(..., gt=0)
    cost: float = Field(..., gt=0)
    date: str

    @field_validator('date')
    @classmethod
    def validate_date(cls, v: str) -> str:
        try:
            datetime.datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

# =====================================================================
# BUSINESS RULES & MUTATIONS (WITH SQLITE TRANSACTIONS)
# =====================================================================
def get_vehicle_by_id(conn, vehicle_id):
    c = conn.cursor()
    c.execute("SELECT * FROM Vehicles WHERE id = ?", (vehicle_id,))
    return c.fetchone()

def get_driver_by_id(conn, driver_id):
    c = conn.cursor()
    c.execute("SELECT * FROM Drivers WHERE id = ?", (driver_id,))
    return c.fetchone()

def dispatch_trip(trip_id: int):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN TRANSACTION;")
        cursor = conn.cursor()
        
        # Load trip details
        cursor.execute("SELECT * FROM Trips WHERE id = ?", (trip_id,))
        trip = cursor.fetchone()
        if not trip:
            raise Exception("Trip not found.")
        
        if trip['status'] != 'Draft':
            raise Exception(f"Cannot dispatch trip in '{trip['status']}' status.")
            
        vehicle = get_vehicle_by_id(conn, trip['vehicle_id'])
        driver = get_driver_by_id(conn, trip['driver_id'])
        
        # Rule 1: Capacity Check
        if trip['cargo_weight'] > vehicle['max_capacity_kg']:
            raise Exception(f"Cargo weight ({trip['cargo_weight']} kg) exceeds vehicle max capacity ({vehicle['max_capacity_kg']} kg).")
            
        # Rule 2: Vehicle Eligibility
        if vehicle['status'] in ('Retired', 'In Shop'):
            raise Exception(f"Vehicle is currently {vehicle['status']} and cannot be dispatched.")
        if vehicle['status'] == 'On Trip':
            raise Exception("Vehicle is already assigned to another active trip.")
            
        # Rule 3: Driver Eligibility
        if driver['status'] == 'Suspended':
            raise Exception("Driver is currently suspended and cannot be dispatched.")
        if driver['status'] == 'On Trip':
            raise Exception("Driver is already assigned to another active trip.")
        
        # Expiry Check (Current date assumed to be July 2026)
        expiry_date = datetime.datetime.strptime(driver['license_expiry'], "%Y-%m-%d").date()
        cutoff_date = datetime.date(2026, 7, 1)
        if expiry_date < cutoff_date:
            raise Exception(f"Driver license has expired (Expiry: {driver['license_expiry']}).")
            
        # Update trip status
        cursor.execute("UPDATE Trips SET status = 'Dispatched' WHERE id = ?", (trip_id,))
        # Update vehicle status
        cursor.execute("UPDATE Vehicles SET status = 'On Trip' WHERE id = ?", (trip['vehicle_id'],))
        # Update driver status
        cursor.execute("UPDATE Drivers SET status = 'On Trip' WHERE id = ?", (trip['driver_id'],))
        
        conn.commit()
        return True, "Trip successfully dispatched."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def complete_trip(trip_id: int, final_odometer: float, fuel_liters: float):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN TRANSACTION;")
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM Trips WHERE id = ?", (trip_id,))
        trip = cursor.fetchone()
        if not trip:
            raise Exception("Trip not found.")
            
        if trip['status'] != 'Dispatched':
            raise Exception(f"Only dispatched trips can be completed. Current status: {trip['status']}")
            
        vehicle = get_vehicle_by_id(conn, trip['vehicle_id'])
        if final_odometer <= vehicle['odometer']:
            raise Exception(f"Final odometer ({final_odometer}) must be greater than vehicle's current odometer ({vehicle['odometer']}).")
            
        # Update trip status, odometer & fuel
        cursor.execute("""
        UPDATE Trips 
        SET status = 'Completed', final_odometer = ?, fuel_consumed_liters = ? 
        WHERE id = ?
        """, (final_odometer, fuel_liters, trip_id))
        
        # Update vehicle odometer and return to Available
        cursor.execute("UPDATE Vehicles SET odometer = ?, status = 'Available' WHERE id = ?", (final_odometer, trip['vehicle_id']))
        # Return driver to Available
        cursor.execute("UPDATE Drivers SET status = 'Available' WHERE id = ?", (trip['driver_id'],))
        
        conn.commit()
        return True, "Trip completed successfully."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def cancel_trip(trip_id: int):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN TRANSACTION;")
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM Trips WHERE id = ?", (trip_id,))
        trip = cursor.fetchone()
        if not trip:
            raise Exception("Trip not found.")
            
        if trip['status'] not in ('Draft', 'Dispatched'):
            raise Exception(f"Cannot cancel trip with status: {trip['status']}")
            
        # If it was Dispatched, release vehicles and drivers
        if trip['status'] == 'Dispatched':
            cursor.execute("UPDATE Vehicles SET status = 'Available' WHERE id = ?", (trip['vehicle_id'],))
            cursor.execute("UPDATE Drivers SET status = 'Available' WHERE id = ?", (trip['driver_id'],))
            
        cursor.execute("UPDATE Trips SET status = 'Cancelled' WHERE id = ?", (trip_id,))
        
        conn.commit()
        return True, "Trip cancelled successfully."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def add_maintenance_log(vehicle_id: int, description: str, cost: float, status: str, date_str: str):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN TRANSACTION;")
        cursor = conn.cursor()
        
        cursor.execute("""
        INSERT INTO MaintenanceLogs (vehicle_id, description, cost, status, date)
        VALUES (?, ?, ?, ?, ?)
        """, (vehicle_id, description, cost, status, date_str))
        
        if status == "Active":
            cursor.execute("UPDATE Vehicles SET status = 'In Shop' WHERE id = ?", (vehicle_id,))
            
        conn.commit()
        return True, "Maintenance log created."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def update_maintenance_status(log_id: int, new_status: str):
    conn = get_db_connection()
    try:
        conn.execute("BEGIN TRANSACTION;")
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM MaintenanceLogs WHERE id = ?", (log_id,))
        log = cursor.fetchone()
        if not log:
            raise Exception("Maintenance log not found.")
            
        cursor.execute("UPDATE MaintenanceLogs SET status = ? WHERE id = ?", (new_status, log_id))
        
        if new_status == "Active":
            cursor.execute("UPDATE Vehicles SET status = 'In Shop' WHERE id = ?", (log['vehicle_id'],))
        elif new_status == "Closed":
            # Check if there are other Active logs for this vehicle
            cursor.execute("SELECT COUNT(*) as cnt FROM MaintenanceLogs WHERE vehicle_id = ? AND status = 'Active'", (log['vehicle_id'],))
            active_count = cursor.fetchone()['cnt']
            if active_count == 0:
                cursor.execute("UPDATE Vehicles SET status = 'Available' WHERE id = ?", (log['vehicle_id'],))
                
        conn.commit()
        return True, f"Maintenance status changed to {new_status}."
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

# =====================================================================
# USER AUTHENTICATION & LOGIN UI
# =====================================================================
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_email = ""
    st.session_state.user_role = ""
    st.session_state.user_id = None
    st.session_state.driver_id = None

def show_login():
    st.markdown(
        """
        <style>
            /* Style only Quick Demo buttons inside column containers on the login page as text links */
            div[data-testid="column"] button:not(form button) {
                background: transparent !important;
                border: none !important;
                border-radius: 0 !important;
                color: #b2c0d2 !important;
                font-weight: 600 !important;
                transition: color 0.3s ease, transform 0.3s ease, text-shadow 0.3s ease !important;
                box-shadow: none !important;
                padding: 8px 12px !important;
            }
            div[data-testid="column"] button:not(form button):hover {
                background: transparent !important;
                color: #0088ff !important;
                transform: translateX(4px) !important;
                text-shadow: 0 0 10px rgba(0, 136, 255, 0.6) !important;
                border: none !important;
                box-shadow: none !important;
            }
        </style>
        <div style="text-align: center; padding: 20px;">
            <h1 style="color: #0056b3; font-weight: 800; font-size: 2.8rem; margin-bottom: 5px;">🚚 TransitOps</h1>
            <p style="color: #6c757d; font-size: 1.2rem; margin-bottom: 30px;">Centralized Fleet Operations & Management Platform</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    st.markdown("<h4 style='text-align: center; color: #495057; margin-bottom: 15px;'>⚡ Quick Demo Sign-In</h4>", unsafe_allow_html=True)
    q_col1, q_col2, q_col3, q_col4 = st.columns(4)
    quick_email = None
    with q_col1:
        if st.button("Manager 🚚", use_container_width=True, help="Log in as Fleet Manager"):
            quick_email = "manager@transitops.com"
    with q_col2:
        if st.button("Driver 👨‍✈️", use_container_width=True, help="Log in as Driver (John Doe)"):
            quick_email = "john@transitops.com"
    with q_col3:
        if st.button("Safety 🛡️", use_container_width=True, help="Log in as Safety Officer"):
            quick_email = "safety@transitops.com"
    with q_col4:
        if st.button("Finance 📊", use_container_width=True, help="Log in as Financial Analyst"):
            quick_email = "finance@transitops.com"
            
    if quick_email:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Users WHERE email = ?", (quick_email,))
        user = cursor.fetchone()
        if user:
            st.session_state.logged_in = True
            st.session_state.user_email = user['email']
            st.session_state.user_role = user['role']
            st.session_state.user_id = user['id']
            
            if user['role'] == 'Driver':
                cursor.execute("SELECT id FROM Drivers WHERE user_id = ?", (user['id'],))
                driver_rec = cursor.fetchone()
                if driver_rec:
                    st.session_state.driver_id = driver_rec['id']
            
            log_action(user['email'], f"Quick demo login (Role: {user['role']}).")
            conn.close()
            st.success(f"Signed in as {user['role']}!")
            st.rerun()
        else:
            conn.close()
            
    st.divider()
    
    col_l1, col_l2, col_l3 = st.columns([1, 1.8, 1])
    with col_l2:
        with st.form("login_form", clear_on_submit=False):
            st.markdown("<h3 style='text-align: center; color: #212529; margin-bottom: 20px;'>Secure Login Form</h3>", unsafe_allow_html=True)
            email = st.text_input("Email Address", placeholder="e.g. manager@transitops.com")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            
            submit_btn = st.form_submit_button("Sign In", use_container_width=True)
            if submit_btn:
                if not email or not password:
                    st.error("Please enter both email and password.")
                else:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    hashed = hash_password(password)
                    cursor.execute("SELECT * FROM Users WHERE email = ? AND password_hash = ?", (email.strip().lower(), hashed))
                    user = cursor.fetchone()
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user_email = user['email']
                        st.session_state.user_role = user['role']
                        st.session_state.user_id = user['id']
                        
                        # If Driver, retrieve driver_id
                        if user['role'] == 'Driver':
                            cursor.execute("SELECT id FROM Drivers WHERE user_id = ?", (user['id'],))
                            driver_rec = cursor.fetchone()
                            if driver_rec:
                                st.session_state.driver_id = driver_rec['id']
                        
                        log_action(user['email'], f"User logged in successfully (Role: {user['role']}).")
                        conn.close()
                        st.success("Successfully logged in!")
                        st.rerun()
                    else:
                        conn.close()
                        st.error("Invalid email or password.")
                        
        st.markdown(
            """
            <div style="margin-top: 30px; padding: 20px; background-color: #ffffff; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); border-left: 5px solid #ffc107;">
                <h5 style="color: #664d03; margin-top: 0; font-weight: 700;">🔑 Demo Credentials (Password: <code style="background-color: #f8f9fa; padding: 2px 6px; border-radius: 4px;">password123</code>):</h5>
                <ul style="color: #41464b; margin-bottom: 0; padding-left: 20px; font-size: 0.95rem; line-height: 1.6;">
                    <li><b>Fleet Manager:</b> manager@transitops.com</li>
                    <li><b>Driver:</b> john@transitops.com (John Doe)</li>
                    <li><b>Safety Officer:</b> safety@transitops.com</li>
                    <li><b>Financial Analyst:</b> finance@transitops.com</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )

if not st.session_state.logged_in:
    show_login()
    st.stop()

# =====================================================================
# SIDEBAR NAVIGATION & RBAC
# =====================================================================
role = st.session_state.user_role
role_pages = {
    'Fleet Manager': ["📊 Dashboard", "🚚 Fleet", "👨 Drivers", "🗺 Trips", "🔧 Maintenance", "⛽ Fuel Logs", "📈 Analytics", "📁 Reports", "⚙ Settings"],
    'Driver': ["📊 Dashboard", "🗺 Trips"],
    'Safety Officer': ["📊 Dashboard", "🚚 Fleet", "👨 Drivers", "🗺 Trips", "🔧 Maintenance"],
    'Financial Analyst': ["📊 Dashboard", "🔧 Maintenance", "⛽ Fuel Logs", "📈 Analytics"]
}

allowed_pages = role_pages.get(role, ["📊 Dashboard"])

st.sidebar.title("🚚 TransitOps")
st.sidebar.markdown(f"**Role:** `{role}`")
st.sidebar.markdown(f"👤 `{st.session_state.user_email}`")

# Collapsible Notifications
try:
    conn_n = get_db_connection()
    cursor_n = conn_n.cursor()
    cursor_n.execute("SELECT * FROM Notifications WHERE is_read = 0 ORDER BY id DESC")
    unread_notifications = cursor_n.fetchall()
    conn_n.close()

    if len(unread_notifications) > 0:
        with st.sidebar.expander(f"🔔 Notifications ({len(unread_notifications)})", expanded=False):
            for n in unread_notifications:
                prefix = "⚠️" if n['type'] == 'Warning' else ("🚨" if n['type'] == 'Alert' else "ℹ️")
                st.markdown(f"**{prefix} {n['type']}**")
                st.caption(n['message'])
                st.caption(n['timestamp'])
                st.divider()
except Exception:
    pass

st.sidebar.divider()

page = st.sidebar.radio("Navigation Menu", allowed_pages)

st.sidebar.divider()
st.sidebar.info("📅 **Operations Context**: July 2026")
st.sidebar.markdown(f"🕒 **Last System Update**:\n`{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`")

if st.sidebar.button("🔓 Sign Out", use_container_width=True):
    log_action(st.session_state.user_email, "User logged out.")
    st.session_state.logged_in = False
    st.session_state.user_email = ""
    st.session_state.user_role = ""
    st.session_state.user_id = None
    st.session_state.driver_id = None
    st.rerun()

# Security sanity check
if page not in allowed_pages:
    st.error("Access Denied: You do not have permission to view this page.")
    st.stop()

# =====================================================================
# 📊 DASHBOARD PAGE
# =====================================================================
if page == "📊 Dashboard":
    st.title("📊 Operations Dashboard")
    
    conn = get_db_connection()
    
    # Load Stats
    vehicles_df = pd.read_sql_query("SELECT * FROM Vehicles", conn)
    drivers_df = pd.read_sql_query("SELECT * FROM Drivers", conn)
    trips_df = pd.read_sql_query("SELECT * FROM Trips", conn)
    
    # Apply Role-Based Filtering for Drivers
    if st.session_state.user_role == 'Driver':
        driver_id = st.session_state.driver_id if st.session_state.driver_id is not None else 0
        trips_df = trips_df[trips_df['driver_id'] == driver_id]
        assigned_vehicle_ids = trips_df['vehicle_id'].unique()
        vehicles_df = vehicles_df[vehicles_df['id'].isin(assigned_vehicle_ids)]
        drivers_df = drivers_df[drivers_df['id'] == driver_id]
    
    # Dashboard Filters
    st.subheader("Filter Summary View")
    col_f1, col_f2 = st.columns(2)
    
    # Active regions from database
    regions_df = pd.read_sql_query("SELECT * FROM Regions", conn)
    region_options = ["All"] + list(regions_df['name'].unique())
    
    with col_f1:
        v_types = ["All"] + list(vehicles_df['type'].unique())
        selected_type = st.selectbox("Vehicle Type Filter", v_types)
    with col_f2:
        selected_region = st.selectbox("Region Filter", region_options)
        
    # Apply filters to DataFrames
    filtered_vehicles = vehicles_df.copy()
    filtered_drivers = drivers_df.copy()
    
    if selected_type != "All":
        filtered_vehicles = filtered_vehicles[filtered_vehicles['type'] == selected_type]
        
    if selected_region != "All":
        reg_id = int(regions_df[regions_df['name'] == selected_region]['id'].values[0])
        filtered_vehicles = filtered_vehicles[filtered_vehicles['region_id'] == reg_id]
        filtered_drivers = filtered_drivers[filtered_drivers['region_id'] == reg_id]
        
    total_vehicles = len(filtered_vehicles)
    avail_vehicles = len(filtered_vehicles[filtered_vehicles['status'] == 'Available'])
    trip_vehicles = len(filtered_vehicles[filtered_vehicles['status'] == 'On Trip'])
    shop_vehicles = len(filtered_vehicles[filtered_vehicles['status'] == 'In Shop'])
    
    avail_drivers = len(filtered_drivers[filtered_drivers['status'] == 'Available'])
    trip_drivers = len(filtered_drivers[filtered_drivers['status'] == 'On Trip'])
    
    utilization = (trip_vehicles / total_vehicles * 100) if total_vehicles > 0 else 0.0
    
    # KPI Grid (3x2 Layout)
    st.divider()
    
    # Row 1
    kpi_r1_c1, kpi_r1_c2, kpi_r1_c3 = st.columns(3)
    with kpi_r1_c1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Total Vehicles</div><div class="metric-value">{total_vehicles}</div></div>', unsafe_allow_html=True)
    with kpi_r1_c2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Available Vehicles</div><div class="metric-value">{avail_vehicles}</div></div>', unsafe_allow_html=True)
    with kpi_r1_c3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Vehicles On Trip</div><div class="metric-value">{trip_vehicles}</div></div>', unsafe_allow_html=True)
        
    # Row 2
    kpi_r2_c1, kpi_r2_c2, kpi_r2_c3 = st.columns(3)
    with kpi_r2_c1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Drivers Available</div><div class="metric-value">{avail_drivers}</div></div>', unsafe_allow_html=True)
    with kpi_r2_c2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Drivers On Trip</div><div class="metric-value">{trip_drivers}</div></div>', unsafe_allow_html=True)
    with kpi_r2_c3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Fleet Utilization</div><div class="metric-value">{utilization:.1f}%</div></div>', unsafe_allow_html=True)

    st.divider()
    
    c_graph1, c_graph2 = st.columns(2)
    with c_graph1:
        st.subheader("Vehicle Status Breakdown")
        status_counts = filtered_vehicles['status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig_status = px.pie(status_counts, values='Count', names='Status', color_discrete_sequence=['#0056b3', '#20c997', '#ffc107', '#dc3545'])
        st.plotly_chart(fig_status, use_container_width=True)
        
    with c_graph2:
        st.subheader("Driver Safety Distribution")
        fig_safety = px.histogram(filtered_drivers, x="safety_score", nbins=10, labels={'safety_score': 'Safety Score'}, color_discrete_sequence=['#6c757d'])
        fig_safety.update_layout(showlegend=False)
        st.plotly_chart(fig_safety, use_container_width=True)

    # Activity Feed
    st.divider()
    st.subheader("Recent Active Operations")
    
    t_tab, m_tab = st.tabs(["📋 Recent Trips", "🔧 Recent Maintenance"])
    with t_tab:
        query_t = """
            SELECT t.id, t.source, t.destination, t.cargo_weight, t.status, v.reg_number, d.name as driver_name 
            FROM Trips t
            JOIN Vehicles v ON t.vehicle_id = v.id
            JOIN Drivers d ON t.driver_id = d.id
        """
        if st.session_state.user_role == 'Driver':
            query_t += f" WHERE t.driver_id = {st.session_state.driver_id if st.session_state.driver_id is not None else 0}"
        query_t += " ORDER BY t.id DESC LIMIT 5"
        recent_trips = pd.read_sql_query(query_t, conn)
        st.dataframe(recent_trips, use_container_width=True)
        
    with m_tab:
        query_m = """
            SELECT m.id, v.reg_number, m.description, m.cost, m.status, m.date
            FROM MaintenanceLogs m
            JOIN Vehicles v ON m.vehicle_id = v.id
        """
        if st.session_state.user_role == 'Driver':
            driver_id = st.session_state.driver_id if st.session_state.driver_id is not None else 0
            query_m += f" WHERE m.vehicle_id IN (SELECT vehicle_id FROM Trips WHERE driver_id = {driver_id})"
        query_m += " ORDER BY m.id DESC LIMIT 5"
        recent_maint = pd.read_sql_query(query_m, conn)
        st.dataframe(recent_maint, use_container_width=True)
        
    conn.close()

# =====================================================================
# 🚖 FLEET & DRIVERS MODULE
# =====================================================================
elif page == "🚚 Fleet":
    st.title("🚚 Fleet Management")
    
    conn = get_db_connection()
    
    # Search & Filtering
    v_search = st.text_input("Search vehicle by Registration Number or Model", "")
    vehicles_q = """
        SELECT v.id, v.reg_number, v.model, v.type, v.max_capacity_kg, v.odometer, v.acquisition_cost, v.status, r.name as region_name, v.region_id
        FROM Vehicles v
        LEFT JOIN Regions r ON v.region_id = r.id
    """
    if v_search:
        vehicles_q += f" WHERE v.reg_number LIKE '%{v_search}%' OR v.model LIKE '%{v_search}%'"
    
    v_data = pd.read_sql_query(vehicles_q, conn)
    st.dataframe(v_data, use_container_width=True)
    
    # Delete Vehicle
    st.subheader("Delete Vehicle")
    del_col1, del_col2 = st.columns([2, 1])
    with del_col1:
        del_v_id = st.selectbox("Select Vehicle to Delete", options=v_data['id'].tolist(), format_func=lambda x: f"{v_data[v_data['id']==x]['reg_number'].values[0]} ({v_data[v_data['id']==x]['model'].values[0]})")
    with del_col2:
        if st.button("Delete Vehicle", key="del_v_btn"):
            try:
                reg = v_data[v_data['id']==del_v_id]['reg_number'].values[0]
                conn.execute("DELETE FROM Vehicles WHERE id = ?", (del_v_id,))
                conn.commit()
                log_action(st.session_state.user_email, f"Deleted vehicle {reg}")
                st.success("Vehicle deleted successfully!")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("Cannot delete vehicle because it is referenced in trips/maintenance/fuel logs.")
            except Exception as ex:
                st.error(f"Error: {ex}")
    
    st.divider()
    
    # Vehicle Entry Form
    st.subheader("Add / Update Vehicle")
    
    # Select vehicle to edit or add new
    v_list = ["-- Add New Vehicle --"] + [f"Edit ID {row['id']}: {row['reg_number']} - {row['model']}" for _, row in v_data.iterrows()]
    v_selected = st.selectbox("Select Action / Vehicle to Edit", v_list)
    
    # Regions dropdown options
    regions_df = pd.read_sql_query("SELECT * FROM Regions", conn)
    regions_options = {row['id']: row['name'] for _, row in regions_df.iterrows()}
    
    # Determine default values
    default_v_id = 0
    default_reg = ""
    default_model = ""
    default_type = "Semi-Truck"
    default_capacity = 0.0
    default_odo = 0.0
    default_cost = 0.0
    default_status = "Available"
    default_region_id = 1
    
    if v_selected != "-- Add New Vehicle --":
        selected_v_id = int(v_selected.split(":")[0].replace("Edit ID ", ""))
        v_row = v_data[v_data['id'] == selected_v_id].iloc[0]
        default_v_id = int(v_row['id'])
        default_reg = str(v_row['reg_number'])
        default_model = str(v_row['model'])
        default_type = str(v_row['type'])
        default_capacity = float(v_row['max_capacity_kg'])
        default_odo = float(v_row['odometer'])
        default_cost = float(v_row['acquisition_cost'])
        default_status = str(v_row['status'])
        default_region_id = int(v_row['region_id']) if pd.notnull(v_row['region_id']) else 1
        
    with st.form("vehicle_form", clear_on_submit=False):
        st.write(f"**Current Action:** {'Creating New Vehicle' if default_v_id == 0 else f'Editing Vehicle ID {default_v_id}'}")
        reg_num = st.text_input("Registration Number", value=default_reg, placeholder="e.g. TR-1004")
        model = st.text_input("Model", value=default_model, placeholder="e.g. Volvo FH16")
        v_types_list = ["Semi-Truck", "Box Truck", "Delivery Van", "Flatbed"]
        v_type = st.selectbox("Vehicle Type", v_types_list, index=v_types_list.index(default_type) if default_type in v_types_list else 0)
        capacity = st.number_input("Max Capacity (kg)", min_value=0.0, step=100.0, value=default_capacity)
        odometer = st.number_input("Current Odometer Reading", min_value=0.0, step=10.0, value=default_odo)
        acq_cost = st.number_input("Acquisition Cost ($)", min_value=0.0, step=1000.0, value=default_cost)
        status_list = ["Available", "On Trip", "In Shop", "Retired"]
        status = st.selectbox("Status", status_list, index=status_list.index(default_status) if default_status in status_list else 0)
        v_region = st.selectbox("Region", options=list(regions_options.keys()), format_func=lambda x: regions_options[x], index=list(regions_options.keys()).index(default_region_id) if default_region_id in regions_options else 0)
        
        submitted = st.form_submit_button("Submit Vehicle")
        if submitted:
            try:
                v_val = VehicleValidator(
                    reg_number=reg_num,
                    model=model,
                    type=v_type,
                    max_capacity_kg=capacity,
                    odometer=odometer,
                    acquisition_cost=acq_cost,
                    status=status,
                    region_id=v_region
                )
                
                cursor = conn.cursor()
                if default_v_id == 0:
                    cursor.execute("""
                    INSERT INTO Vehicles (reg_number, model, type, max_capacity_kg, odometer, acquisition_cost, status, region_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (v_val.reg_number, v_val.model, v_val.type, v_val.max_capacity_kg, v_val.odometer, v_val.acquisition_cost, v_val.status, v_val.region_id))
                    log_action(st.session_state.user_email, f"Registered new vehicle: {v_val.reg_number}")
                    st.success("Vehicle registered successfully!")
                else:
                    cursor.execute("""
                    UPDATE Vehicles 
                    SET reg_number=?, model=?, type=?, max_capacity_kg=?, odometer=?, acquisition_cost=?, status=?, region_id=?
                    WHERE id=?
                    """, (v_val.reg_number, v_val.model, v_val.type, v_val.max_capacity_kg, v_val.odometer, v_val.acquisition_cost, v_val.status, v_val.region_id, default_v_id))
                    log_action(st.session_state.user_email, f"Updated vehicle ID {default_v_id} ({v_val.reg_number})")
                    st.success("Vehicle updated successfully!")
                conn.commit()
                st.rerun()
            except Exception as ve:
                st.error(f"Validation failed: {ve}")
                
    conn.close()

elif page == "👨 Drivers":
    st.title("👨 Driver Directory")
    
    conn = get_db_connection()
    
    d_search = st.text_input("Search driver by Name or License Number", "")
    drivers_q = """
        SELECT d.id, d.user_id, d.name, d.license_number, d.license_category, d.license_expiry, d.contact, d.safety_score, d.status, r.name as region_name, d.region_id
        FROM Drivers d
        LEFT JOIN Regions r ON d.region_id = r.id
    """
    if d_search:
        drivers_q += f" WHERE d.name LIKE '%{d_search}%' OR d.license_number LIKE '%{d_search}%'"
        
    d_data = pd.read_sql_query(drivers_q, conn)
    st.dataframe(d_data, use_container_width=True)
    
    # Delete Driver
    st.subheader("Delete Driver")
    del_d_col1, del_d_col2 = st.columns([2, 1])
    with del_d_col1:
        del_d_id = st.selectbox("Select Driver to Delete", options=d_data['id'].tolist(), format_func=lambda x: f"{d_data[d_data['id']==x]['name'].values[0]} ({d_data[d_data['id']==x]['license_number'].values[0]})")
    with del_d_col2:
        if st.button("Delete Driver", key="del_d_btn"):
            try:
                name = d_data[d_data['id']==del_d_id]['name'].values[0]
                conn.execute("DELETE FROM Drivers WHERE id = ?", (del_d_id,))
                conn.commit()
                log_action(st.session_state.user_email, f"Deleted driver {name}")
                st.success("Driver deleted successfully!")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("Cannot delete driver because they are referenced in trips.")
            except Exception as ex:
                st.error(f"Error: {ex}")
                
    st.divider()
    
    # Driver Entry Form
    st.subheader("Add / Update Driver")
    
    # Select driver to edit or add new
    d_list = ["-- Add New Driver --"] + [f"Edit ID {row['id']}: {row['name']} ({row['license_number']})" for _, row in d_data.iterrows()]
    d_selected = st.selectbox("Select Action / Driver to Edit", d_list)
    
    # Regions dropdown options
    regions_df = pd.read_sql_query("SELECT * FROM Regions", conn)
    regions_options = {row['id']: row['name'] for _, row in regions_df.iterrows()}
    
    # Determine default values
    default_d_id = 0
    default_name = ""
    default_license_num = ""
    default_license_cat = ""
    default_license_exp = datetime.date(2027, 1, 1)
    default_contact = ""
    default_safety_score = 90.0
    default_status = "Available"
    default_region_id = 1
    
    if d_selected != "-- Add New Driver --":
        selected_d_id = int(d_selected.split(":")[0].replace("Edit ID ", ""))
        d_row = d_data[d_data['id'] == selected_d_id].iloc[0]
        default_d_id = int(d_row['id'])
        default_name = str(d_row['name'])
        default_license_num = str(d_row['license_number'])
        default_license_cat = str(d_row['license_category'])
        try:
            default_license_exp = datetime.datetime.strptime(str(d_row['license_expiry']), "%Y-%m-%d").date()
        except Exception:
            default_license_exp = datetime.date(2027, 1, 1)
        default_contact = str(d_row['contact'])
        default_safety_score = float(d_row['safety_score'])
        default_status = str(d_row['status'])
        default_region_id = int(d_row['region_id']) if pd.notnull(d_row['region_id']) else 1
        
    with st.form("driver_form", clear_on_submit=False):
        st.write(f"**Current Action:** {'Creating New Driver' if default_d_id == 0 else f'Editing Driver ID {default_d_id}'}")
        d_name = st.text_input("Full Name", value=default_name, placeholder="e.g. John Doe")
        license_num = st.text_input("License Number", value=default_license_num, placeholder="e.g. DL-12345")
        license_cat = st.text_input("License Category", value=default_license_cat, placeholder="e.g. Heavy Combination")
        license_exp = st.date_input("License Expiry Date", value=default_license_exp)
        contact = st.text_input("Contact Info (Phone/Email)", value=default_contact)
        safety_score = st.slider("Safety Score", min_value=0.0, max_value=100.0, value=default_safety_score)
        status_d_list = ["Available", "On Trip", "Off Duty", "Suspended"]
        d_status = st.selectbox("Status", status_d_list, index=status_d_list.index(default_status) if default_status in status_d_list else 0)
        d_region = st.selectbox("Region", options=list(regions_options.keys()), format_func=lambda x: regions_options[x], index=list(regions_options.keys()).index(default_region_id) if default_region_id in regions_options else 0)
        
        d_submitted = st.form_submit_button("Submit Driver")
        if d_submitted:
            try:
                d_val = DriverValidator(
                    name=d_name,
                    license_number=license_num,
                    license_category=license_cat,
                    license_expiry=str(license_exp),
                    contact=contact,
                    safety_score=safety_score,
                    status=d_status,
                    region_id=d_region
                )
                
                cursor = conn.cursor()
                if default_d_id == 0:
                    cursor.execute("""
                    INSERT INTO Drivers (name, license_number, license_category, license_expiry, contact, safety_score, status, region_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (d_val.name, d_val.license_number, d_val.license_category, d_val.license_expiry, d_val.contact, d_val.safety_score, d_val.status, d_val.region_id))
                    log_action(st.session_state.user_email, f"Registered new driver: {d_val.name}")
                    st.success("Driver added successfully!")
                else:
                    cursor.execute("""
                    UPDATE Drivers 
                    SET name=?, license_number=?, license_category=?, license_expiry=?, contact=?, safety_score=?, status=?, region_id=?
                    WHERE id=?
                    """, (d_val.name, d_val.license_number, d_val.license_category, d_val.license_expiry, d_val.contact, d_val.safety_score, d_val.status, d_val.region_id, default_d_id))
                    log_action(st.session_state.user_email, f"Updated driver ID {default_d_id} ({d_val.name})")
                    st.success("Driver updated successfully!")
                conn.commit()
                st.rerun()
            except Exception as ve:
                st.error(f"Validation failed: {ve}")
                
    conn.close()

# =====================================================================
# 🗺️ TRIP MANAGEMENT
# =====================================================================
elif page == "🗺 Trips":
    st.title("🗺 Trip & Dispatch Control")
    
    conn = get_db_connection()
    
    # Load Lists for dropdowns
    available_vehicles = pd.read_sql_query("SELECT * FROM Vehicles WHERE status = 'Available'", conn)
    available_drivers = pd.read_sql_query("SELECT * FROM Drivers WHERE status = 'Available'", conn)
    
    # Display dispatch forms
    if st.session_state.user_role == 'Driver':
        st.info("ℹ️ **Trip Creation restricted:** Only Fleet Managers can create new cargo trip drafts.")
    else:
        st.subheader("Create a New Cargo Trip")
        with st.form("new_trip_form", clear_on_submit=True):
            source = st.text_input("Source Location")
            destination = st.text_input("Destination Location")
            
            # Vehicle & Driver dropdown options
            v_options = {row['id']: f"{row['reg_number']} - {row['model']} (Cap: {row['max_capacity_kg']}kg)" for _, row in available_vehicles.iterrows()}
            d_options = {row['id']: f"{row['name']} (Safety: {row['safety_score']})" for _, row in available_drivers.iterrows()}
            
            vehicle_sel = st.selectbox("Select Available Vehicle", options=list(v_options.keys()), format_func=lambda x: v_options[x])
            driver_sel = st.selectbox("Select Available Driver", options=list(d_options.keys()), format_func=lambda x: d_options[x])
            
            cargo_weight = st.number_input("Cargo Weight (kg)", min_value=0.0, step=100.0)
            planned_dist = st.number_input("Planned Distance (km)", min_value=0.0, step=10.0)
            revenue = st.number_input("Estimated Revenue ($)", min_value=0.0, step=100.0)
            
            create_submitted = st.form_submit_button("Save Trip Draft")
            if create_submitted:
                try:
                    trip_val = TripValidator(
                        source=source,
                        destination=destination,
                        vehicle_id=vehicle_sel,
                        driver_id=driver_sel,
                        cargo_weight=cargo_weight,
                        planned_distance=planned_dist,
                        status="Draft",
                        revenue=revenue
                    )
                    
                    # Check Cargo Weight vs Vehicle Max Capacity immediately
                    cursor = conn.cursor()
                    cursor.execute("SELECT max_capacity_kg FROM Vehicles WHERE id = ?", (trip_val.vehicle_id,))
                    max_cap = cursor.fetchone()['max_capacity_kg']
                    if trip_val.cargo_weight > max_cap:
                        st.error(f"Cannot create draft: Cargo weight {trip_val.cargo_weight} kg exceeds vehicle capacity of {max_cap} kg.")
                    else:
                        cursor.execute("""
                        INSERT INTO Trips (source, destination, vehicle_id, driver_id, cargo_weight, planned_distance, status, revenue)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (trip_val.source, trip_val.destination, trip_val.vehicle_id, trip_val.driver_id, trip_val.cargo_weight, trip_val.planned_distance, "Draft", trip_val.revenue))
                        conn.commit()
                        st.success("Trip Draft created successfully!")
                        st.rerun()
                except Exception as ve:
                    st.error(f"Validation failed: {ve}")
                
    st.divider()
    
    # Active / Draft Trips workflow controls
    st.subheader("Operational Trips Workflow")
    query_ops = """
        SELECT t.id, t.source, t.destination, t.cargo_weight, t.planned_distance, t.status, t.revenue,
               v.reg_number, d.name as driver_name, v.odometer as current_odo
        FROM Trips t
        JOIN Vehicles v ON t.vehicle_id = v.id
        JOIN Drivers d ON t.driver_id = d.id
        WHERE t.status IN ('Draft', 'Dispatched')
    """
    if st.session_state.user_role == 'Driver':
        query_ops += f" AND t.driver_id = {st.session_state.driver_id if st.session_state.driver_id is not None else 0}"
    
    ops_trips = pd.read_sql_query(query_ops, conn)
    
    if len(ops_trips) == 0:
        st.info("No active or draft trips found.")
    else:
        st.dataframe(ops_trips, use_container_width=True)
        
        # Select active trip to transition
        selected_trip_id = st.selectbox("Select Trip to Process", options=ops_trips['id'].tolist(), format_func=lambda x: f"Trip #{x}: {ops_trips[ops_trips['id']==x]['source'].values[0]} to {ops_trips[ops_trips['id']==x]['destination'].values[0]} ({ops_trips[ops_trips['id']==x]['status'].values[0]})")
        
        trip_status = ops_trips[ops_trips['id'] == selected_trip_id]['status'].values[0]
        curr_odo = ops_trips[ops_trips['id'] == selected_trip_id]['current_odo'].values[0]
        
        col_w1, col_w2, col_w3 = st.columns(3)
        with col_w1:
            if trip_status == 'Draft':
                if st.session_state.user_role == 'Driver':
                    st.info("⌛ Waiting for Fleet Manager to dispatch this trip.")
                else:
                    if st.button("🚀 Dispatch Trip", key="dispatch_btn"):
                        success, msg = dispatch_trip(selected_trip_id)
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
            else:
                st.warning("Trip already dispatched.")
                
        with col_w2:
            if trip_status == 'Dispatched':
                st.markdown("##### Complete Parameters")
                final_odo = st.number_input("Final Odometer Reading", min_value=float(curr_odo), value=float(curr_odo)+100.0)
                fuel_consumed = st.number_input("Fuel Consumed (Liters)", min_value=0.1, value=50.0)
                
                if st.button("✅ Complete Trip", key="complete_btn"):
                    success, msg = complete_trip(selected_trip_id, final_odo, fuel_consumed)
                    if success:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
            else:
                st.info("Dispatch the trip first to complete it.")
                
        with col_w3:
            if st.session_state.user_role == 'Driver':
                st.info("🔒 Cancellation is restricted to Fleet Managers.")
            else:
                if st.button("❌ Cancel Trip", key="cancel_btn"):
                    success, msg = cancel_trip(selected_trip_id)
                    if success:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    # Historical completed/cancelled trips
    st.divider()
    st.subheader("Historical & Archived Trips")
    query_hist = """
        SELECT t.id, t.source, t.destination, t.cargo_weight, t.status, t.final_odometer, t.fuel_consumed_liters, t.revenue,
               v.reg_number, d.name as driver_name
        FROM Trips t
        JOIN Vehicles v ON t.vehicle_id = v.id
        JOIN Drivers d ON t.driver_id = d.id
        WHERE t.status IN ('Completed', 'Cancelled')
    """
    if st.session_state.user_role == 'Driver':
        query_hist += f" AND t.driver_id = {st.session_state.driver_id if st.session_state.driver_id is not None else 0}"
        
    hist_trips = pd.read_sql_query(query_hist, conn)
    st.dataframe(hist_trips, use_container_width=True)
    
    conn.close()

elif page == "🔧 Maintenance":
    st.title("🔧 Fleet Maintenance Logging")
    
    conn = get_db_connection()
    
    # Load maintenance records
    m_logs = pd.read_sql_query("""
        SELECT m.id, v.reg_number, m.description, m.cost, m.status, m.date, v.id as vehicle_id
        FROM MaintenanceLogs m
        JOIN Vehicles v ON m.vehicle_id = v.id
    """, conn)
    
    st.dataframe(m_logs, use_container_width=True)
    
    # Toggle Maintenance Status
    if len(m_logs) > 0:
        st.subheader("Change Maintenance Status")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            log_sel = st.selectbox(
                "Select Maintenance Record",
                options=m_logs['id'].tolist(),
                format_func=lambda x: f"Log #{x}: {m_logs[m_logs['id']==x]['reg_number'].values[0]} - {m_logs[m_logs['id']==x]['description'].values[0]} ({m_logs[m_logs['id']==x]['status'].values[0]})"
            )
        with col_m2:
            current_stat = m_logs[m_logs['id']==log_sel]['status'].values[0]
            new_stat = "Closed" if current_stat == "Active" else "Active"
            if st.button(f"Mark as {new_stat}", key="toggle_maint_btn"):
                success, msg = update_maintenance_status(log_sel, new_stat)
                if success:
                    log_action(st.session_state.user_email, f"Changed maintenance status to {new_stat} on log #{log_sel}")
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
                    
    st.divider()
    
    # New Maintenance Entry
    st.subheader("Create Maintenance Record")
    vehicles_list = pd.read_sql_query("SELECT id, reg_number, model FROM Vehicles WHERE status != 'Retired'", conn)
    
    with st.form("new_maint_form", clear_on_submit=True):
        v_options = {row['id']: f"{row['reg_number']} - {row['model']}" for _, row in vehicles_list.iterrows()}
        v_sel = st.selectbox("Vehicle", options=list(v_options.keys()), format_func=lambda x: v_options[x])
        desc = st.text_input("Description of Maintenance Work")
        cost = st.number_input("Cost ($)", min_value=0.0, step=50.0)
        m_status = st.selectbox("Status", ["Active", "Closed"])
        m_date = st.date_input("Date of Maintenance", value=datetime.date(2026, 7, 12))
        
        maint_submitted = st.form_submit_button("Record Maintenance")
        if maint_submitted:
            try:
                maint_val = MaintenanceLogValidator(
                    vehicle_id=v_sel,
                    description=desc,
                    cost=cost,
                    status=m_status,
                    date=str(m_date)
                )
                
                success, msg = add_maintenance_log(maint_val.vehicle_id, maint_val.description, maint_val.cost, maint_val.status, maint_val.date)
                if success:
                    reg = v_options[v_sel].split(" - ")[0]
                    log_action(st.session_state.user_email, f"Created maintenance log for vehicle {reg} (Cost: ${maint_val.cost})")
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
            except Exception as ex:
                st.error(f"Validation failed: {ex}")
                
    conn.close()

elif page == "⛽ Fuel Logs":
    st.title("⛽ Fuel logs")
    
    conn = get_db_connection()
    
    # Fuel records
    fuel_logs = pd.read_sql_query("""
        SELECT f.id, v.reg_number, f.liters, f.cost, f.date
        FROM FuelLogs f
        JOIN Vehicles v ON f.vehicle_id = v.id
    """, conn)
    
    st.dataframe(fuel_logs, use_container_width=True)
    
    # Running totals
    tot_liters = fuel_logs['liters'].sum()
    tot_cost = fuel_logs['cost'].sum()
    
    c_t1, c_t2 = st.columns(2)
    with c_t1:
        st.metric("Total Fuel Consumed (Liters)", f"{tot_liters:.1f} L")
    with c_t2:
        st.metric("Total Fuel Spend ($)", f"${tot_cost:,.2f}")
        
    st.divider()
    
    # New Fuel Entry Form
    st.subheader("Record Fuel Fill-up")
    vehicles_list = pd.read_sql_query("SELECT id, reg_number, model FROM Vehicles WHERE status != 'Retired'", conn)
    
    with st.form("new_fuel_form", clear_on_submit=True):
        v_options = {row['id']: f"{row['reg_number']} - {row['model']}" for _, row in vehicles_list.iterrows()}
        v_sel = st.selectbox("Vehicle", options=list(v_options.keys()), format_func=lambda x: v_options[x])
        liters = st.number_input("Liters Filled", min_value=0.1, step=10.0)
        cost = st.number_input("Cost ($)", min_value=0.1, step=20.0)
        f_date = st.date_input("Date", value=datetime.date(2026, 7, 12))
        
        fuel_submitted = st.form_submit_button("Record Fuel Fill-up")
        if fuel_submitted:
            try:
                fuel_val = FuelLogValidator(
                    vehicle_id=v_sel,
                    liters=liters,
                    cost=cost,
                    date=str(f_date)
                )
                
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO FuelLogs (vehicle_id, liters, cost, date)
                VALUES (?, ?, ?, ?)
                """, (fuel_val.vehicle_id, fuel_val.liters, fuel_val.cost, fuel_val.date))
                
                reg = v_options[v_sel].split(" - ")[0]
                log_action(st.session_state.user_email, f"Recorded fuel fill-up for vehicle {reg} ({fuel_val.liters} L, Cost: ${fuel_val.cost})")
                
                conn.commit()
                st.success("Fuel fill-up recorded successfully!")
                st.rerun()
            except Exception as ex:
                st.error(f"Validation failed: {ex}")
                
    conn.close()

# =====================================================================
# 📈 ANALYTICS
# =====================================================================
elif page == "📈 Analytics":
    st.title("📈 Fleet & Operations Analytics")
    
    conn = get_db_connection()
    
    # Load Tables
    v_df = pd.read_sql_query("SELECT * FROM Vehicles", conn)
    t_df = pd.read_sql_query("SELECT * FROM Trips", conn)
    m_df = pd.read_sql_query("SELECT * FROM MaintenanceLogs", conn)
    f_df = pd.read_sql_query("SELECT * FROM FuelLogs", conn)
    d_df = pd.read_sql_query("SELECT * FROM Drivers", conn)
    
    # Aggregated calculations
    total_maint = m_df['cost'].sum()
    total_fuel = f_df['cost'].sum()
    total_revenue = t_df[t_df['status']=='Completed']['revenue'].sum()
    completed_trips_count = len(t_df[t_df['status']=='Completed'])
    
    # ROI calculations
    total_acq_cost = v_df['acquisition_cost'].sum()
    net_profit = total_revenue - total_maint - total_fuel
    fleet_roi = (net_profit / total_acq_cost * 100) if total_acq_cost > 0 else 0.0
    
    # KPI Grid
    col_a1, col_a2, col_a3, col_a4 = st.columns(4)
    with col_a1:
        st.metric("Total Completed Revenue", f"${total_revenue:,.2f}")
    with col_a2:
        st.metric("Total Maintenance Cost", f"${total_maint:,.2f}")
    with col_a3:
        st.metric("Total Fuel Spend", f"${total_fuel:,.2f}")
    with col_a4:
        st.metric("Net Profit / ROI", f"${net_profit:,.2f} ({fleet_roi:.2f}%)")
        
    st.divider()
    
    # Row 1 Charts: Expenses & Completion
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.subheader("Vehicle Lifecycle Expenses")
        vehicle_costs = []
        for _, vehicle in v_df.iterrows():
            v_maint = m_df[m_df['vehicle_id'] == vehicle['id']]['cost'].sum()
            v_fuel = f_df[f_df['vehicle_id'] == vehicle['id']]['cost'].sum()
            vehicle_costs.append({
                "Vehicle": vehicle['reg_number'],
                "Acquisition Cost": vehicle['acquisition_cost'],
                "Maintenance Cost": v_maint,
                "Fuel Cost": v_fuel
            })
        v_costs_df = pd.DataFrame(vehicle_costs)
        if not v_costs_df.empty:
            fig_expenses = px.bar(
                v_costs_df,
                x="Vehicle",
                y=["Acquisition Cost", "Maintenance Cost", "Fuel Cost"],
                title="Vehicle Lifecycle Expenses Breakdown",
                labels={"value": "Cost ($)", "variable": "Expense Category"},
                barmode="stack",
                color_discrete_sequence=['#0056b3', '#ffc107', '#dc3545']
            )
            st.plotly_chart(fig_expenses, use_container_width=True)
            
    with col_c2:
        st.subheader("Trip Completion Distribution")
        status_counts = t_df['status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        if not status_counts.empty:
            fig_completion = px.pie(
                status_counts,
                names='Status',
                values='Count',
                title="Trip Status Rate",
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig_completion, use_container_width=True)
            
    st.divider()
    
    # Row 2 Charts: Top Performers & Active Drivers
    col_c3, col_c2_2 = st.columns(2)
    with col_c3:
        st.subheader("Top Performing Vehicles")
        v_revenue = pd.read_sql_query("""
            SELECT v.reg_number, SUM(t.revenue) as total_revenue
            FROM Trips t
            JOIN Vehicles v ON t.vehicle_id = v.id
            WHERE t.status = 'Completed'
            GROUP BY v.reg_number
            ORDER BY total_revenue DESC
        """, conn)
        if not v_revenue.empty:
            fig_top_vehicles = px.bar(
                v_revenue,
                x="reg_number",
                y="total_revenue",
                title="Top Vehicles by Completed Revenue",
                labels={"reg_number": "Vehicle Registration", "total_revenue": "Revenue ($)"},
                color="total_revenue",
                color_continuous_scale="Viridis"
            )
            st.plotly_chart(fig_top_vehicles, use_container_width=True)
        else:
            st.info("No completed trip revenue to calculate top vehicle performances.")
            
    with col_c2_2:
        st.subheader("Most Active Drivers")
        d_activity = pd.read_sql_query("""
            SELECT d.name, COUNT(t.id) as trips_count
            FROM Trips t
            JOIN Drivers d ON t.driver_id = d.id
            WHERE t.status IN ('Dispatched', 'Completed')
            GROUP BY d.name
            ORDER BY trips_count DESC
        """, conn)
        if not d_activity.empty:
            fig_active_drivers = px.bar(
                d_activity,
                x="name",
                y="trips_count",
                title="Trips Dispatched/Completed per Driver",
                labels={"name": "Driver Name", "trips_count": "Trips Handled"},
                color="trips_count",
                color_continuous_scale="Plasma"
            )
            st.plotly_chart(fig_active_drivers, use_container_width=True)
        else:
            st.info("No active operations activity to calculate driver performance.")
            
    st.divider()
    
    # Row 3: Revenue vs Cost line chart
    st.subheader("Revenue vs Cost Trends")
    rev_by_month = pd.read_sql_query("SELECT strftime('%Y-%m', date) as month, SUM(amount) as revenue FROM Revenue GROUP BY month", conn)
    maint_by_month = pd.read_sql_query("SELECT strftime('%Y-%m', date) as month, SUM(cost) as cost FROM MaintenanceLogs GROUP BY month", conn)
    fuel_by_month = pd.read_sql_query("SELECT strftime('%Y-%m', date) as month, SUM(cost) as cost FROM FuelLogs GROUP BY month", conn)
    
    months = sorted(list(set(rev_by_month['month'].dropna().tolist() + maint_by_month['month'].dropna().tolist() + fuel_by_month['month'].dropna().tolist())))
    trend_data = []
    for m in months:
        rev = rev_by_month[rev_by_month['month'] == m]['revenue'].sum()
        maint = maint_by_month[maint_by_month['month'] == m]['cost'].sum()
        fuel = fuel_by_month[fuel_by_month['month'] == m]['cost'].sum()
        trend_data.append({
            "Month": m,
            "Revenue": rev,
            "Operational Costs": maint + fuel,
            "Net Profit": rev - (maint + fuel)
        })
    trend_df = pd.DataFrame(trend_data)
    if not trend_df.empty:
        fig_trend = px.line(
            trend_df,
            x="Month",
            y=["Revenue", "Operational Costs", "Net Profit"],
            title="Monthly Margin Progression",
            labels={"value": "Amount ($)"},
            markers=True,
            color_discrete_sequence=['#20c997', '#dc3545', '#0056b3']
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Insufficient historical monthly data to display margins progression.")
        
    conn.close()

elif page == "📁 Reports":
    st.title("📁 Reports & Exports Engine")
    st.markdown("### Generate and Download Custom Reports")
    
    conn = get_db_connection()
    report_type = st.selectbox("Select Report Type", ["Vehicles Registry", "Drivers Directory", "Trips Log", "Maintenance History", "Fuel Logs"])
    
    if report_type == "Vehicles Registry":
        df = pd.read_sql_query("SELECT * FROM Vehicles", conn)
    elif report_type == "Drivers Directory":
        df = pd.read_sql_query("SELECT * FROM Drivers", conn)
    elif report_type == "Trips Log":
        df = pd.read_sql_query("SELECT * FROM Trips", conn)
    elif report_type == "Maintenance History":
        df = pd.read_sql_query("SELECT * FROM MaintenanceLogs", conn)
    else:
        df = pd.read_sql_query("SELECT * FROM FuelLogs", conn)
        
    st.dataframe(df, use_container_width=True)
    
    is_empty = df.empty
    if is_empty:
        st.warning("No records available for the selected report.")
        
    st.divider()
    st.subheader("Download Formats")
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        csv_data = "" if is_empty else df.to_csv(index=False)
        st.download_button(
            label=f"Download {report_type} (CSV)",
            data=csv_data,
            file_name=f"{report_type.lower().replace(' ', '_')}.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=is_empty
        )
    with col_d2:
        excel_data = b""
        if not is_empty:
            try:
                import io
                towrite = io.BytesIO()
                df.to_excel(towrite, index=False, header=True, engine='openpyxl')
                towrite.seek(0)
                excel_data = towrite.getvalue()
            except Exception as e:
                st.error(f"Excel generation failed: {e}. Please ensure openpyxl is installed.")
                
        st.download_button(
            label=f"Download {report_type} (Excel)",
            data=excel_data,
            file_name=f"{report_type.lower().replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            disabled=is_empty
        )
            
    conn.close()

elif page == "⚙ Settings":
    st.title("⚙️ Operations Settings & Administration")
    
    tab_s1, tab_s2, tab_s3 = st.tabs(["🔄 Database Backup & Restore", "📜 Audit Logs Viewer", "🔧 System Maintenance"])
    
    with tab_s1:
        st.subheader("Backup & Restore SQLite Database")
        
        backup_dir = "backups"
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
            
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            if st.button("Create Database Backup", use_container_width=True):
                if os.path.exists(DB_FILE):
                    import shutil
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    backup_file = os.path.join(backup_dir, f"transitops_backup_{timestamp}.db")
                    shutil.copy2(DB_FILE, backup_file)
                    log_action(st.session_state.user_email, f"Created database backup: {backup_file}")
                    st.success(f"Backup created successfully: `{backup_file}`")
                else:
                    st.error("No active database found to backup.")
        
        with col_b2:
            backups = sorted([f for f in os.listdir(backup_dir) if f.endswith(".db")], reverse=True)
            if len(backups) == 0:
                st.info("No database backups found.")
            else:
                selected_backup = st.selectbox("Select Backup to Restore", backups)
                if st.button("Restore Selected Backup", use_container_width=True):
                    import shutil
                    backup_path = os.path.join(backup_dir, selected_backup)
                    try:
                        shutil.copy2(backup_path, DB_FILE)
                        log_action(st.session_state.user_email, f"Restored database from backup: {selected_backup}")
                        st.success(f"Database successfully restored from `{selected_backup}`! Rerunning app...")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to restore backup: {e}")
                        
    with tab_s2:
        st.subheader("System Audit Logs")
        conn = get_db_connection()
        logs_df = pd.read_sql_query("SELECT * FROM AuditLogs ORDER BY id DESC LIMIT 100", conn)
        st.dataframe(logs_df, use_container_width=True)
        conn.close()
        
    with tab_s3:
        st.subheader("Developer Tools")
        st.warning("Warning: Resetting the database will delete all current operational records and re-seed the system.")
        if st.button("Reset & Reseed Database", key="reset_db_btn", use_container_width=True):
            if os.path.exists(DB_FILE):
                try:
                    os.remove(DB_FILE)
                except Exception:
                    conn_temp = get_db_connection()
                    conn_temp.close()
                    try:
                        os.remove(DB_FILE)
                    except Exception as ex:
                        st.error(f"Could not delete database: {ex}. Please close connections.")
            init_db()
            st.success("Database has been reset and seeded with initial values!")
            st.rerun()
