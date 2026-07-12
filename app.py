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

# Premium stylesheet injector
st.markdown(
    """
    <style>
        /* General styling */
        .main {
            background-color: #f8f9fa;
        }
        /* Custom card styling */
        .metric-card {
            background-color: #ffffff;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            border-left: 5px solid #0056b3;
            margin-bottom: 15px;
        }
        .metric-title {
            font-size: 0.9rem;
            color: #6c757d;
            text-transform: uppercase;
            font-weight: 600;
            margin-bottom: 5px;
        }
        .metric-value {
            font-size: 1.8rem;
            color: #212529;
            font-weight: 700;
        }
        /* Status badges */
        .badge {
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 0.85rem;
            font-weight: 600;
            display: inline-block;
        }
        .badge-available { background-color: #d1e7dd; color: #0f5132; }
        .badge-ontrip { background-color: #cfe2ff; color: #084298; }
        .badge-inshop { background-color: #fff3cd; color: #664d03; }
        .badge-retired { background-color: #f8d7da; color: #842029; }
        .badge-suspended { background-color: #f8d7da; color: #842029; }
        .badge-offduty { background-color: #e2e3e5; color: #41464b; }
        .badge-draft { background-color: #e2e3e5; color: #41464b; }
        .badge-dispatched { background-color: #fff3cd; color: #664d03; }
        .badge-completed { background-color: #d1e7dd; color: #0f5132; }
        .badge-cancelled { background-color: #f8d7da; color: #842029; }
        .badge-active { background-color: #fff3cd; color: #664d03; }
        .badge-closed { background-color: #d1e7dd; color: #0f5132; }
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

def init_db():
    # Schema check for migration: if user_id column doesn't exist in Drivers, reset DB
    if os.path.exists(DB_FILE):
        try:
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("SELECT user_id FROM Drivers LIMIT 1")
            conn.close()
        except sqlite3.OperationalError:
            conn.close()
            try:
                os.remove(DB_FILE)
            except Exception:
                pass

    conn = get_db_connection()
    cursor = conn.cursor()
    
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
        status TEXT NOT NULL CHECK(status IN ('Available', 'On Trip', 'In Shop', 'Retired'))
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
        FOREIGN KEY(user_id) REFERENCES Users(id)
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
    
    conn.commit()
    
    # Seed Data if empty
    cursor.execute("SELECT COUNT(*) as cnt FROM Vehicles")
    if cursor.fetchone()['cnt'] == 0:
        seed_data(conn)
        
    conn.close()

def seed_data(conn):
    cursor = conn.cursor()
    # Hash for 'password123'
    pwd_hash = "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f"
    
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
    
    # Vehicles
    cursor.executemany("""
    INSERT INTO Vehicles (reg_number, model, type, max_capacity_kg, odometer, acquisition_cost, status)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [
        ("TR-1001", "Volvo FH16 Heavy Duty", "Semi-Truck", 25000.0, 120500.0, 150000.0, "Available"),
        ("TR-1002", "Scania V8 Streamline", "Semi-Truck", 26000.0, 85200.0, 165000.0, "Available"),
        ("TR-1003", "Isuzu NPR Cargo", "Box Truck", 8000.0, 43100.0, 55000.0, "Available")
    ])
    
    # Drivers (license_expiry must be past July 2026 to be dispatchable)
    cursor.executemany("""
    INSERT INTO Drivers (user_id, name, license_number, license_category, license_expiry, contact, safety_score, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (user_map["john@transitops.com"], "John Doe", "DL-987654321", "Heavy Combination", "2027-08-15", "+1-555-0101", 95.0, "Available"),
        (user_map["jane@transitops.com"], "Jane Smith", "DL-567890123", "Heavy Combination", "2028-12-01", "+1-555-0102", 98.0, "Available"),
        (user_map["bob@transitops.com"], "Bob Johnson", "DL-112233445", "Medium Rigid", "2026-05-10", "+1-555-0103", 82.0, "Available") # Expired (July 2026)
    ])
    
    # Historical Completed Trip
    cursor.execute("""
    INSERT INTO Trips (source, destination, vehicle_id, driver_id, cargo_weight, planned_distance, status, final_odometer, fuel_consumed_liters, revenue)
    VALUES ('Warehouse A', 'Distribution Hub B', 1, 1, 15000.0, 450.0, 'Completed', 120950.0, 135.0, 1200.0)
    """)
    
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
        <div style="text-align: center; padding: 20px;">
            <h1 style="color: #0056b3; font-weight: 800; font-size: 2.8rem; margin-bottom: 5px;">🚚 TransitOps</h1>
            <p style="color: #6c757d; font-size: 1.2rem; margin-bottom: 30px;">Centralized Fleet Operations & Management Platform</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    col_l1, col_l2, col_l3 = st.columns([1, 1.8, 1])
    with col_l2:
        with st.form("login_form", clear_on_submit=False):
            st.markdown("<h3 style='text-align: center; color: #212529; margin-bottom: 20px;'>Secure Login</h3>", unsafe_allow_html=True)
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
    'Fleet Manager': ["📊 Dashboard", "🚖 Fleet & Drivers", "🗺️ Trip Management", "🔧 Maintenance & Fuel", "📈 Analytics", "⚙️ Settings"],
    'Driver': ["📊 Dashboard", "🗺️ Trip Management"],
    'Safety Officer': ["📊 Dashboard", "🚖 Fleet & Drivers", "🗺️ Trip Management", "🔧 Maintenance & Fuel"],
    'Financial Analyst': ["📊 Dashboard", "🔧 Maintenance & Fuel", "📈 Analytics"]
}

allowed_pages = role_pages.get(role, ["📊 Dashboard"])

st.sidebar.title("🚚 TransitOps")
st.sidebar.markdown(f"**Role:** `{role}`")
st.sidebar.markdown(f"👤 `{st.session_state.user_email}`")
st.sidebar.divider()

page = st.sidebar.radio("Navigation Menu", allowed_pages)

st.sidebar.divider()
st.sidebar.info("📅 **Operations Context**: July 2026")

if st.sidebar.button("🔓 Sign Out", use_container_width=True):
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
    
    total_vehicles = len(vehicles_df)
    avail_vehicles = len(vehicles_df[vehicles_df['status'] == 'Available'])
    trip_vehicles = len(vehicles_df[vehicles_df['status'] == 'On Trip'])
    shop_vehicles = len(vehicles_df[vehicles_df['status'] == 'In Shop'])
    
    avail_drivers = len(drivers_df[drivers_df['status'] == 'Available'])
    trip_drivers = len(drivers_df[drivers_df['status'] == 'On Trip'])
    
    utilization = (trip_vehicles / total_vehicles * 100) if total_vehicles > 0 else 0.0
    
    # Dashboard Filters
    st.subheader("Filter Summary View")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        v_types = ["All"] + list(vehicles_df['type'].unique())
        selected_type = st.selectbox("Vehicle Type Filter", v_types)
    with col_f2:
        # Mock regions support
        regions = ["All", "North East", "West Coast", "Central", "South"]
        selected_region = st.selectbox("Region Filter (Mock)", regions)
        
    # KPI Grid
    st.divider()
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    with kpi_col1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Total Vehicles</div><div class="metric-value">{total_vehicles}</div></div>', unsafe_allow_html=True)
    with kpi_col2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Available Vehicles</div><div class="metric-value">{avail_vehicles}</div></div>', unsafe_allow_html=True)
    with kpi_col3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Vehicles On Trip</div><div class="metric-value">{trip_vehicles}</div></div>', unsafe_allow_html=True)
    with kpi_col4:
        st.markdown(f'<div class="metric-card"><div class="metric-title">In Shop / Retired</div><div class="metric-value">{shop_vehicles} / {len(vehicles_df[vehicles_df["status"]=="Retired"])}</div></div>', unsafe_allow_html=True)

    kpi_col5, kpi_col6, kpi_col7, _ = st.columns(4)
    with kpi_col5:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Drivers Available</div><div class="metric-value">{avail_drivers}</div></div>', unsafe_allow_html=True)
    with kpi_col6:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Drivers On Trip</div><div class="metric-value">{trip_drivers}</div></div>', unsafe_allow_html=True)
    with kpi_col7:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Fleet Utilization</div><div class="metric-value">{utilization:.1f}%</div></div>', unsafe_allow_html=True)

    st.divider()
    
    c_graph1, c_graph2 = st.columns(2)
    with c_graph1:
        st.subheader("Vehicle Status Breakdown")
        status_counts = vehicles_df['status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig_status = px.pie(status_counts, values='Count', names='Status', color_discrete_sequence=['#0056b3', '#20c997', '#ffc107', '#dc3545'])
        st.plotly_chart(fig_status, use_container_width=True)
        
    with c_graph2:
        st.subheader("Driver Safety Distribution")
        fig_safety = px.histogram(drivers_df, x="safety_score", nbins=10, labels={'safety_score': 'Safety Score'}, color_discrete_sequence=['#6c757d'])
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
elif page == "🚖 Fleet & Drivers":
    st.title("🚖 Fleet & Driver Management")
    
    f_tabs = st.tabs(["🚚 Vehicles List & Entry", "👨‍✈️ Drivers List & Entry"])
    
    # ------------------ VEHICLES TAB ------------------
    with f_tabs[0]:
        st.header("Vehicles Registry")
        
        # Vehicle DB Management
        conn = get_db_connection()
        
        # Search & Filtering
        v_search = st.text_input("Search vehicle by Registration Number or Model", "")
        vehicles_q = "SELECT * FROM Vehicles"
        if v_search:
            vehicles_q += f" WHERE reg_number LIKE '%{v_search}%' OR model LIKE '%{v_search}%'"
        
        v_data = pd.read_sql_query(vehicles_q, conn)
        st.dataframe(v_data, use_container_width=True)
        
        # Delete Dialog Check
        st.subheader("Delete Vehicle")
        del_col1, del_col2 = st.columns([2, 1])
        with del_col1:
            del_v_id = st.selectbox("Select Vehicle to Delete", options=v_data['id'].tolist(), format_func=lambda x: f"{v_data[v_data['id']==x]['reg_number'].values[0]} ({v_data[v_data['id']==x]['model'].values[0]})")
        with del_col2:
            if st.button("Delete Vehicle", key="del_v_btn"):
                try:
                    conn.execute("DELETE FROM Vehicles WHERE id = ?", (del_v_id,))
                    conn.commit()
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
        
        # Determine default values
        default_v_id = 0
        default_reg = ""
        default_model = ""
        default_type = "Semi-Truck"
        default_capacity = 0.0
        default_odo = 0.0
        default_cost = 0.0
        default_status = "Available"
        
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
                        status=status
                    )
                    
                    cursor = conn.cursor()
                    if default_v_id == 0:
                        # Create
                        cursor.execute("""
                        INSERT INTO Vehicles (reg_number, model, type, max_capacity_kg, odometer, acquisition_cost, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (v_val.reg_number, v_val.model, v_val.type, v_val.max_capacity_kg, v_val.odometer, v_val.acquisition_cost, v_val.status))
                        st.success("Vehicle registered successfully!")
                    else:
                        # Update
                        cursor.execute("""
                        UPDATE Vehicles 
                        SET reg_number=?, model=?, type=?, max_capacity_kg=?, odometer=?, acquisition_cost=?, status=?
                        WHERE id=?
                        """, (v_val.reg_number, v_val.model, v_val.type, v_val.max_capacity_kg, v_val.odometer, v_val.acquisition_cost, v_val.status, default_v_id))
                        st.success("Vehicle updated successfully!")
                    conn.commit()
                    st.rerun()
                except Exception as ve:
                    st.error(f"Validation failed: {ve}")
                    
        conn.close()
 
    # ------------------ DRIVERS TAB ------------------
    with f_tabs[1]:
        st.header("Drivers Directory")
        
        conn = get_db_connection()
        
        d_search = st.text_input("Search driver by Name or License Number", "")
        drivers_q = "SELECT * FROM Drivers"
        if d_search:
            drivers_q += f" WHERE name LIKE '%{d_search}%' OR license_number LIKE '%{d_search}%'"
            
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
                    conn.execute("DELETE FROM Drivers WHERE id = ?", (del_d_id,))
                    conn.commit()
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
        
        # Determine default values
        default_d_id = 0
        default_name = ""
        default_license_num = ""
        default_license_cat = ""
        default_license_exp = datetime.date(2027, 1, 1)
        default_contact = ""
        default_safety_score = 90.0
        default_status = "Available"
        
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
                        status=d_status
                    )
                    
                    cursor = conn.cursor()
                    if default_d_id == 0:
                        cursor.execute("""
                        INSERT INTO Drivers (name, license_number, license_category, license_expiry, contact, safety_score, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (d_val.name, d_val.license_number, d_val.license_category, d_val.license_expiry, d_val.contact, d_val.safety_score, d_val.status))
                        st.success("Driver added successfully!")
                    else:
                        cursor.execute("""
                        UPDATE Drivers 
                        SET name=?, license_number=?, license_category=?, license_expiry=?, contact=?, safety_score=?, status=?
                        WHERE id=?
                        """, (d_val.name, d_val.license_number, d_val.license_category, d_val.license_expiry, d_val.contact, d_val.safety_score, d_val.status, default_d_id))
                        st.success("Driver updated successfully!")
                    conn.commit()
                    st.rerun()
                except Exception as ve:
                    st.error(f"Validation failed: {ve}")
                    
        conn.close()

# =====================================================================
# 🗺️ TRIP MANAGEMENT
# =====================================================================
elif page == "🗺️ Trip Management":
    st.title("🗺️ Trip & Dispatch Control")
    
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

# =====================================================================
# 🔧 MAINTENANCE & FUEL
# =====================================================================
elif page == "🔧 Maintenance & Fuel":
    st.title("🔧 Maintenance & Fuel Logs")
    
    m_tabs = st.tabs(["🔧 Maintenance Log", "⛽ Fuel filling Logs"])
    
    # ------------------ MAINTENANCE TAB ------------------
    with m_tabs[0]:
        st.header("Fleet Maintenance Logging")
        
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
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                except Exception as ex:
                    st.error(f"Validation failed: {ex}")
                    
        conn.close()

    # ------------------ FUEL TAB ------------------
    with m_tabs[1]:
        st.header("Fuel Logs")
        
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
    # Net Operations ROI = (Revenue - Maintenance - Fuel) / (Total Acquisition Cost of all vehicles)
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
    
    # 1. Operational Cost per Vehicle (Maintenance + Fuel)
    st.subheader("Operational Cost per Vehicle")
    costs_per_vehicle = []
    for _, vehicle in v_df.iterrows():
        v_maint = m_df[m_df['vehicle_id'] == vehicle['id']]['cost'].sum()
        v_fuel = f_df[f_df['vehicle_id'] == vehicle['id']]['cost'].sum()
        costs_per_vehicle.append({
            "Vehicle": vehicle['reg_number'],
            "Maintenance Cost": v_maint,
            "Fuel Cost": v_fuel,
            "Total Cost": v_maint + v_fuel
        })
    cost_df = pd.DataFrame(costs_per_vehicle)
    if not cost_df.empty:
        fig_cost = px.bar(cost_df, x="Vehicle", y=["Maintenance Cost", "Fuel Cost"], title="Vehicle Expenses Breakout", barmode="stack", color_discrete_sequence=['#ffc107', '#dc3545'])
        st.plotly_chart(fig_cost, use_container_width=True)
        
    # 2. Fuel Efficiency (Distance / Fuel)
    st.subheader("Fuel Efficiency by Completed Trip")
    comp_trips = t_df[t_df['status']=='Completed'].copy()
    if not comp_trips.empty:
        # Fetch registration numbers for the trips
        comp_trips['vehicle_reg'] = comp_trips['vehicle_id'].apply(lambda x: v_df[v_df['id']==x]['reg_number'].values[0] if x in v_df['id'].values else "Unknown")
        comp_trips['Fuel Efficiency (km/L)'] = comp_trips['planned_distance'] / comp_trips['fuel_consumed_liters']
        
        fig_fuel_eff = px.bar(comp_trips, x="id", y="Fuel Efficiency (km/L)", color="vehicle_reg", title="Fuel Efficiency per Completed Trip (Planned Distance / Consumed Liters)")
        st.plotly_chart(fig_fuel_eff, use_container_width=True)
    else:
        st.info("No completed trips with fuel metrics to analyze.")
        
    st.divider()
    
    # CSV Exports
    st.subheader("📥 Export Fleet Data")
    col_e1, col_e2, col_e3, col_e4 = st.columns(4)
    with col_e1:
        st.download_button("Export Vehicles CSV", v_df.to_csv(index=False), "vehicles.csv", "text/csv")
    with col_e2:
        st.download_button("Export Trips CSV", t_df.to_csv(index=False), "trips.csv", "text/csv")
    with col_e3:
        st.download_button("Export Drivers CSV", d_df.to_csv(index=False), "drivers.csv", "text/csv")
    with col_e4:
        st.download_button("Export Maintenance CSV", m_df.to_csv(index=False), "maintenance.csv", "text/csv")
        
    conn.close()

# =====================================================================
# ⚙️ SETTINGS
# =====================================================================
elif page == "⚙️ Settings":
    st.title("⚙️ Operations Settings")
    st.markdown("### Database & Environment Setup")
    
    st.info("Current Mode: Local SQLite database.")
    
    st.divider()
    st.warning("Developer actions")
    if st.button("Reset & Reseed Database", key="reset_db_btn"):
        if os.path.exists(DB_FILE):
            os.remove(DB_FILE)
        init_db()
        st.success("Database has been reset and seeded with initial values!")
        st.rerun()
