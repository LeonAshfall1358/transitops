# TransitOps - Centralized Fleet Operations Platform

TransitOps is a modern, premium centralized fleet management portal built with Streamlit, Plotly, SQLite, and Python. It delivers operational dashboards, real-time dispatch workflows, maintenance logs, expense analytics, and role-based permissions to streamline logistics operations.

---

## 🚀 Key Features

*   📊 **Operations Dashboard**: Visualizes overall fleet utilization, vehicle statuses, driver safety distributions, and real-time operational feeds.
*   🚖 **Fleet & Driver Management**: Allows registration, modification, deletion, and searching of vehicles and drivers.
*   🗺️ **Trip & Dispatch Control**: Handles the full lifecycle of cargo runs—from draft creation and manager dispatch to driver completion (including odometer and fuel consumption validation).
*   🔧 **Maintenance & Fuel Logs**: Tracks service logs, costs, fuel fill-ups, and changes vehicle states (e.g., placing vehicles in the shop).
*   📈 **Analytics**: Analyzes stack expenses breakout per vehicle, fuel efficiency metrics (km/L), and overall Operational Return on Investment (ROI).
*   🔑 **Role-Based Access Control (RBAC)**: Protects views and restricts page navigation according to specific user roles.

---

## 🔑 User Roles & Permissions

The application restricts features based on four defined user roles:

| Role | Allowed Pages | Access Level |
| :--- | :--- | :--- |
| **Fleet Manager** | All pages | Full administrator access (creation, dispatch, cancellation, database resets). |
| **Driver** | Dashboard, Trip Management | Filtered to see only their assigned vehicles/runs; can record completion parameters. |
| **Safety Officer** | Dashboard, Fleet & Drivers, Trip Management, Maintenance & Fuel | Read/write access to safety logs, drivers directories, and maintenance. |
| **Financial Analyst** | Dashboard, Maintenance & Fuel, Analytics | Full view of expenses, fuel, maintenance logs, and ROI sheets. |

### 🔑 Demo Credentials (Password: `password123`)

*   **Fleet Manager**: `manager@transitops.com`
*   **Driver (John Doe)**: `john@transitops.com`
*   **Safety Officer**: `safety@transitops.com`
*   **Financial Analyst**: `finance@transitops.com`

---

## 🛠️ Tech Stack & Setup

*   **Front-End UI**: Streamlit
*   **Data Science & Visualization**: Pandas, Plotly Express
*   **Database**: SQLite (SQLAlchemy/Pydantic validation layer)
*   **Authentication**: Secure SHA256 hashed password verification

### Installation

1.  **Clone the repository** and navigate to the project directory:
    ```bash
    cd transitops
    ```

2.  **Install dependencies**:
    ```bash
    pip install streamlit pandas plotly pydantic
    ```

3.  **Run the application**:
    ```bash
    streamlit run app.py
    ```
