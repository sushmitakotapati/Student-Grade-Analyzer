
import sqlite3

DB_NAME = "student_grades.db"


def get_connection():
    """Create and return a database connection."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    """Create all required project database tables."""

    with get_connection() as conn:

        # Student information
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                roll_number TEXT NOT NULL UNIQUE,
                branch TEXT NOT NULL,
                batch TEXT NOT NULL,
                section TEXT NOT NULL,
                academic_year TEXT,
                semester INTEGER,
                email TEXT,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Subject information
        conn.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_code TEXT UNIQUE,
                subject_name TEXT NOT NULL,
                credits REAL NOT NULL DEFAULT 0
            )
        """)

        # Exam information
        conn.execute("""
            CREATE TABLE IF NOT EXISTS exams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_name TEXT NOT NULL,
                exam_type TEXT NOT NULL,
                academic_year TEXT,
                semester INTEGER
            )
        """)

        # Marks for each student, subject and exam
        conn.execute("""
            CREATE TABLE IF NOT EXISTS marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                exam_id INTEGER NOT NULL,
                marks_obtained REAL NOT NULL,
                max_marks REAL NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (subject_id) REFERENCES subjects(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (exam_id) REFERENCES exams(id)
                    ON DELETE CASCADE,
                UNIQUE(student_id, subject_id, exam_id)
            )
        """)

        # Configurable grading rules
        conn.execute("""
            CREATE TABLE IF NOT EXISTS grade_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                min_percentage REAL NOT NULL,
                max_percentage REAL NOT NULL,
                letter_grade TEXT NOT NULL,
                grade_point REAL NOT NULL
            )
        """)

    print("Database and tables created successfully!")


if __name__ == "__main__":
    create_tables()
