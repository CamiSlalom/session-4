"""
Slalom Capabilities Management System API

A FastAPI application that enables Slalom consultants to register their
capabilities and manage consulting expertise across the organization.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import json
import os
import sqlite3
from pathlib import Path

app = FastAPI(title="Slalom Capabilities Management API",
              description="API for managing consulting capabilities and consultant expertise")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# SQLite database location
DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "capabilities.db"


# Seed data used to bootstrap an empty local database
SEED_CAPABILITIES = {
    "Cloud Architecture": {
        "description": "Design and implement scalable cloud solutions using AWS, Azure, and GCP",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["AWS Solutions Architect", "Azure Architect Expert"],
        "industry_verticals": ["Healthcare", "Financial Services", "Retail"],
        "capacity": 40,  # hours per week available across team
        "consultants": ["alice.smith@slalom.com", "bob.johnson@slalom.com"]
    },
    "Data Analytics": {
        "description": "Advanced data analysis, visualization, and machine learning solutions",
        "practice_area": "Technology", 
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Tableau Desktop Specialist", "Power BI Expert", "Google Analytics"],
        "industry_verticals": ["Retail", "Healthcare", "Manufacturing"],
        "capacity": 35,
        "consultants": ["emma.davis@slalom.com", "sophia.wilson@slalom.com"]
    },
    "DevOps Engineering": {
        "description": "CI/CD pipeline design, infrastructure automation, and containerization",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"], 
        "certifications": ["Docker Certified Associate", "Kubernetes Admin", "Jenkins Certified"],
        "industry_verticals": ["Technology", "Financial Services"],
        "capacity": 30,
        "consultants": ["john.brown@slalom.com", "olivia.taylor@slalom.com"]
    },
    "Digital Strategy": {
        "description": "Digital transformation planning and strategic technology roadmaps",
        "practice_area": "Strategy",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Digital Transformation Certificate", "Agile Certified Practitioner"],
        "industry_verticals": ["Healthcare", "Financial Services", "Government"],
        "capacity": 25,
        "consultants": ["liam.anderson@slalom.com", "noah.martinez@slalom.com"]
    },
    "Change Management": {
        "description": "Organizational change leadership and adoption strategies",
        "practice_area": "Operations",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Prosci Certified", "Lean Six Sigma Black Belt"],
        "industry_verticals": ["Healthcare", "Manufacturing", "Government"],
        "capacity": 20,
        "consultants": ["ava.garcia@slalom.com", "mia.rodriguez@slalom.com"]
    },
    "UX/UI Design": {
        "description": "User experience design and digital product innovation",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Adobe Certified Expert", "Google UX Design Certificate"],
        "industry_verticals": ["Retail", "Healthcare", "Technology"],
        "capacity": 30,
        "consultants": ["amelia.lee@slalom.com", "harper.white@slalom.com"]
    },
    "Cybersecurity": {
        "description": "Information security strategy, risk assessment, and compliance",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["CISSP", "CISM", "CompTIA Security+"],
        "industry_verticals": ["Financial Services", "Healthcare", "Government"],
        "capacity": 25,
        "consultants": ["ella.clark@slalom.com", "scarlett.lewis@slalom.com"]
    },
    "Business Intelligence": {
        "description": "Enterprise reporting, data warehousing, and business analytics",
        "practice_area": "Technology",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Microsoft BI Certification", "Qlik Sense Certified"],
        "industry_verticals": ["Retail", "Manufacturing", "Financial Services"],
        "capacity": 35,
        "consultants": ["james.walker@slalom.com", "benjamin.hall@slalom.com"]
    },
    "Agile Coaching": {
        "description": "Agile transformation and team coaching for scaled delivery",
        "practice_area": "Operations",
        "skill_levels": ["Emerging", "Proficient", "Advanced", "Expert"],
        "certifications": ["Certified Scrum Master", "SAFe Agilist", "ICAgile Certified"],
        "industry_verticals": ["Technology", "Financial Services", "Healthcare"],
        "capacity": 20,
        "consultants": ["charlotte.young@slalom.com", "henry.king@slalom.com"]
    }
}


MIGRATIONS = [
    (
        1,
        [
            """
            CREATE TABLE IF NOT EXISTS capabilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                practice_area TEXT NOT NULL,
                skill_levels_json TEXT NOT NULL,
                certifications_json TEXT NOT NULL,
                industry_verticals_json TEXT NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 0
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS consultants (
                email TEXT PRIMARY KEY
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS capability_consultants (
                capability_id INTEGER NOT NULL,
                consultant_email TEXT NOT NULL,
                PRIMARY KEY (capability_id, consultant_email),
                FOREIGN KEY (capability_id) REFERENCES capabilities(id) ON DELETE CASCADE,
                FOREIGN KEY (consultant_email) REFERENCES consultants(email) ON DELETE CASCADE
            )
            """,
        ],
    )
]


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def apply_migrations(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    applied_versions = {
        row["version"]
        for row in connection.execute("SELECT version FROM schema_migrations")
    }

    for version, statements in MIGRATIONS:
        if version in applied_versions:
            continue

        for statement in statements:
            connection.execute(statement)

        connection.execute(
            "INSERT INTO schema_migrations(version) VALUES (?)",
            (version,),
        )


def seed_capabilities(connection: sqlite3.Connection) -> None:
    existing_count = connection.execute(
        "SELECT COUNT(*) AS count FROM capabilities"
    ).fetchone()["count"]
    if existing_count > 0:
        return

    for capability_name, details in SEED_CAPABILITIES.items():
        cursor = connection.execute(
            """
            INSERT INTO capabilities (
                name,
                description,
                practice_area,
                skill_levels_json,
                certifications_json,
                industry_verticals_json,
                capacity
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                capability_name,
                details["description"],
                details["practice_area"],
                json.dumps(details["skill_levels"]),
                json.dumps(details["certifications"]),
                json.dumps(details["industry_verticals"]),
                details["capacity"],
            ),
        )
        capability_id = cursor.lastrowid

        for consultant_email in details["consultants"]:
            connection.execute(
                "INSERT OR IGNORE INTO consultants(email) VALUES (?)",
                (consultant_email,),
            )
            connection.execute(
                """
                INSERT INTO capability_consultants(capability_id, consultant_email)
                VALUES (?, ?)
                """,
                (capability_id, consultant_email),
            )


def initialize_database() -> None:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as connection:
        apply_migrations(connection)
        seed_capabilities(connection)
        connection.commit()


def fetch_capabilities() -> dict:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                c.id,
                c.name,
                c.description,
                c.practice_area,
                c.skill_levels_json,
                c.certifications_json,
                c.industry_verticals_json,
                c.capacity,
                cc.consultant_email
            FROM capabilities c
            LEFT JOIN capability_consultants cc
              ON c.id = cc.capability_id
            ORDER BY c.name, cc.consultant_email
            """
        ).fetchall()

    capabilities = {}
    for row in rows:
        capability_name = row["name"]
        if capability_name not in capabilities:
            capabilities[capability_name] = {
                "description": row["description"],
                "practice_area": row["practice_area"],
                "skill_levels": json.loads(row["skill_levels_json"]),
                "certifications": json.loads(row["certifications_json"]),
                "industry_verticals": json.loads(row["industry_verticals_json"]),
                "capacity": row["capacity"],
                "consultants": [],
            }

        consultant_email = row["consultant_email"]
        if consultant_email:
            capabilities[capability_name]["consultants"].append(consultant_email)

    return capabilities


initialize_database()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/capabilities")
def get_capabilities():
    return fetch_capabilities()


@app.post("/capabilities/{capability_name}/register")
def register_for_capability(capability_name: str, email: str):
    """Register a consultant for a capability"""
    with get_connection() as connection:
        capability_row = connection.execute(
            "SELECT id FROM capabilities WHERE name = ?",
            (capability_name,),
        ).fetchone()
        if not capability_row:
            raise HTTPException(status_code=404, detail="Capability not found")

        connection.execute(
            "INSERT OR IGNORE INTO consultants(email) VALUES (?)",
            (email,),
        )

        try:
            connection.execute(
                """
                INSERT INTO capability_consultants(capability_id, consultant_email)
                VALUES (?, ?)
                """,
                (capability_row["id"], email),
            )
            connection.commit()
        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise HTTPException(
                    status_code=400,
                    detail="Consultant is already registered for this capability",
                ) from exc
            raise

    return {"message": f"Registered {email} for {capability_name}"}


@app.delete("/capabilities/{capability_name}/unregister")
def unregister_from_capability(capability_name: str, email: str):
    """Unregister a consultant from a capability"""
    with get_connection() as connection:
        capability_row = connection.execute(
            "SELECT id FROM capabilities WHERE name = ?",
            (capability_name,),
        ).fetchone()
        if not capability_row:
            raise HTTPException(status_code=404, detail="Capability not found")

        cursor = connection.execute(
            """
            DELETE FROM capability_consultants
            WHERE capability_id = ? AND consultant_email = ?
            """,
            (capability_row["id"], email),
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=400,
                detail="Consultant is not registered for this capability",
            )

        connection.commit()

    return {"message": f"Unregistered {email} from {capability_name}"}
