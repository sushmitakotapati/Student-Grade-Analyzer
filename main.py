
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Student Grade Analyzer",
    page_icon="🎓",
    layout="wide"
)

DB_PATH = Path(__file__).with_name("student_grade_analyzer.db")

STUDENTS = [
    ("Ammulu", "CSE (AI & ML)", "2nd Year", "2-1", 100, "O"),
    ("Rohan", "CSE", "1st Year", "1-2", 48, "C"),
    ("Naveena", "CSE (AI & ML)", "3rd Year", "3-1", 60, "A"),
    ("Diya", "ECE", "2nd Year", "2-2", 38, "E"),
    ("Latha", "IT", "1st Year", "1-1", 35, "E"),
    ("Arun", "CSE", "4th Year", "4-1", 32, "D"),
    ("Vani", "EEE", "3rd Year", "3-2", 28, "F"),
    ("Spoorthi", "CSE (Data Science)", "2nd Year", "2-1", 25, "F"),
    ("Vyshnav", "Mechanical", "1st Year", "1-2", 22, "F"),
    ("Sathvik", "Civil", "4th Year", "4-2", 18, "F"),
    ("Narendra", "CSE", "3rd Year", "3-1", 15, "F"),
    ("Sathish", "ECE", "2nd Year", "2-2", 10, "F"),
]

SUBJECTS = [
    "Programming Fundamentals",
    "Mathematics",
    "Computer Basics",
    "Communication Skills",
    "Digital Systems",
]

SEMESTERS = [
    "1-1", "1-2", "2-1", "2-2",
    "3-1", "3-2", "4-1", "4-2"
]

EXAM_SCHEDULE = [
    ("Mid-1", "2026-10-10", "2026-10-18"),
    ("Mid-2", "2026-10-25", "2026-11-02"),
    ("Semester End", "2026-11-10", "2026-11-25"),
]


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def execute(query, params=()):
    with get_connection() as conn:
        conn.execute(query, params)
        conn.commit()


def read_df(query, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=params)


def initialize_database():
    with get_connection() as conn:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                branch TEXT NOT NULL,
                year TEXT NOT NULL,
                semester TEXT NOT NULL,
                percentage REAL NOT NULL DEFAULT 0,
                grade TEXT NOT NULL DEFAULT 'F'
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS exams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                semester TEXT NOT NULL,
                exam_date TEXT NOT NULL,
                result_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Completed',
                result_status TEXT NOT NULL DEFAULT 'Published',
                UNIQUE(name, semester)
            );

            CREATE TABLE IF NOT EXISTS marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                exam_id INTEGER NOT NULL,
                marks REAL NOT NULL,
                max_marks REAL NOT NULL DEFAULT 100,
                UNIQUE(student_id, subject_id, exam_id),
                FOREIGN KEY(student_id) REFERENCES students(id)
                    ON DELETE CASCADE,
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
                    ON DELETE CASCADE,
                FOREIGN KEY(exam_id) REFERENCES exams(id)
                    ON DELETE CASCADE
            );
        """)

        student_count = conn.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        if student_count == 0:
            conn.executemany("""
                INSERT INTO students
                (name, branch, year, semester, percentage, grade)
                VALUES (?, ?, ?, ?, ?, ?)
            """, STUDENTS)

        conn.executemany(
            "INSERT OR IGNORE INTO subjects(name) VALUES (?)",
            [(subject,) for subject in SUBJECTS]
        )

        for semester in SEMESTERS:
            for exam_name, exam_date, result_date in EXAM_SCHEDULE:
                conn.execute("""
                    INSERT OR IGNORE INTO exams
                    (name, semester, exam_date, result_date,
                     status, result_status)
                    VALUES (?, ?, ?, ?, 'Completed', 'Published')
                """, (exam_name, semester, exam_date, result_date))

        marks_count = conn.execute(
            "SELECT COUNT(*) FROM marks"
        ).fetchone()[0]

        if marks_count == 0:
            students = conn.execute(
                "SELECT id, semester, percentage FROM students"
            ).fetchall()

            subjects = conn.execute(
                "SELECT id FROM subjects ORDER BY id"
            ).fetchall()

            for student in students:
                exams = conn.execute("""
                    SELECT id FROM exams
                    WHERE semester = ?
                    ORDER BY date(exam_date), id
                """, (student["semester"],)).fetchall()

                for exam in exams:
                    for subject in subjects:
                        conn.execute("""
                            INSERT OR IGNORE INTO marks
                            (student_id, subject_id, exam_id, marks, max_marks)
                            VALUES (?, ?, ?, ?, 100)
                        """, (
                            student["id"],
                            subject["id"],
                            exam["id"],
                            float(student["percentage"])
                        ))


initialize_database()


# --------------------------------------------------
# DATA FUNCTIONS
# --------------------------------------------------

def students_df():
    return read_df("""
        SELECT id, name, branch, year, semester, percentage, grade
        FROM students
        ORDER BY name
    """)


def subjects_df():
    return read_df(
        "SELECT id, name FROM subjects ORDER BY name"
    )


def exams_df():
    return read_df("""
        SELECT id, name, semester, exam_date, result_date,
               status, result_status
        FROM exams
        ORDER BY date(exam_date), semester
    """)


def performance_df():
    return read_df("""
        SELECT
            s.id,
            s.name,
            s.branch,
            s.year,
            s.semester,
            s.percentage,
            s.grade,
            COALESCE(SUM(m.marks), 0) AS total_marks,
            COALESCE(SUM(m.max_marks), 0) AS maximum_marks
        FROM students s
        LEFT JOIN marks m ON m.student_id = s.id
        GROUP BY s.id
        ORDER BY s.name
    """)


def student_label(student_id, frame):
    row = frame.loc[frame["id"] == student_id].iloc[0]
    return (
        f'{row["name"]} | {row["branch"]} | {row["semester"]}'
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🎓 Student Grade Analyzer")
st.sidebar.caption("Academic Performance Management")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Student Management",
        "Subject Management",
        "Exam Management",
        "Marks Entry",
        "Performance Analysis",
        "Semester-wise Grades",
        "Reports",
        "Grade Settings",
    ]
)

st.sidebar.divider()
st.sidebar.caption("Academic Records")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.title("🎓 Student Grade Analyzer")
    st.write("Academic performance overview")

    students = students_df()
    performance = performance_df()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Students", len(students))
    c2.metric("Branches", students["branch"].nunique())
    c3.metric("Semesters", students["semester"].nunique())
    c4.metric(
        "Average Percentage",
        f'{performance["percentage"].mean():.1f}%'
    )

    st.subheader("Student Performance")

    chart_data = performance.sort_values(
        "percentage", ascending=False
    )

    st.plotly_chart(
        px.bar(
            chart_data,
            x="name",
            y="percentage",
            color="grade",
            title="Percentage by Student",
            range_y=[0, 100],
            text_auto=".1f"
        ),
        width="stretch"
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Students by Branch")

        branch_data = (
            students["branch"]
            .value_counts()
            .rename_axis("Branch")
            .reset_index(name="Students")
        )

        st.plotly_chart(
            px.pie(
                branch_data,
                names="Branch",
                values="Students",
                hole=0.4,
                title="Branch Distribution"
            ),
            width="stretch"
        )

    with right:
        st.subheader("Students by Semester")

        semester_data = (
            students["semester"]
            .value_counts()
            .rename_axis("Semester")
            .reset_index(name="Students")
        )

        st.plotly_chart(
            px.bar(
                semester_data,
                x="Semester",
                y="Students",
                text_auto=True,
                title="Semester Distribution"
            ),
            width="stretch"
        )

    st.subheader("Top Performing Students")

    st.dataframe(
        performance.sort_values(
            "percentage", ascending=False
        ).head(5),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# STUDENT MANAGEMENT
# --------------------------------------------------

elif page == "Student Management":

    st.title("👩‍🎓 Student Management")

    view_tab, add_tab, edit_tab = st.tabs(
        ["View Students", "Add Student", "Edit Student"]
    )

    with view_tab:

        current_students = students_df()

        st.dataframe(
            current_students,
            width="stretch",
            hide_index=True
        )

        if not current_students.empty:

            delete_id = st.selectbox(
                "Select student to delete",
                current_students["id"].tolist(),
                format_func=lambda value: student_label(
                    value, current_students
                ),
                key="delete_student_id"
            )

            if st.button("Delete Student"):
                execute(
                    "DELETE FROM students WHERE id = ?",
                    (delete_id,)
                )
                st.success("Student deleted successfully.")
                st.rerun()

    with add_tab:

        with st.form("add_student_form"):

            name = st.text_input("Student Name")

            branch = st.selectbox(
                "Branch",
                [
                    "CSE",
                    "CSE (AI & ML)",
                    "CSE (Data Science)",
                    "ECE",
                    "EEE",
                    "IT",
                    "Mechanical",
                    "Civil"
                ]
            )

            year = st.selectbox(
                "Year",
                ["1st Year", "2nd Year", "3rd Year", "4th Year"]
            )

            semester = st.selectbox("Semester", SEMESTERS)

            submitted = st.form_submit_button("Add Student")

            if submitted:

                if not name.strip():
                    st.error("Please enter the student name.")

                else:
                    execute("""
                        INSERT INTO students
                        (name, branch, year, semester, percentage, grade)
                        VALUES (?, ?, ?, ?, 0, 'F')
                    """, (
                        name.strip(),
                        branch,
                        year,
                        semester
                    ))

                    st.success("Student added successfully.")
                    st.rerun()

    with edit_tab:

        current_students = students_df()

        if current_students.empty:
            st.info("No student records available.")

        else:

            edit_id = st.selectbox(
                "Choose student",
                current_students["id"].tolist(),
                format_func=lambda value: student_label(
                    value, current_students
                ),
                key="edit_student_id"
            )

            selected = current_students[
                current_students["id"] == edit_id
            ].iloc[0]

            with st.form("edit_student_form"):

                edit_name = st.text_input(
                    "Name",
                    value=selected["name"]
                )

                branch_options = [
                    "CSE",
                    "CSE (AI & ML)",
                    "CSE (Data Science)",
                    "ECE",
                    "EEE",
                    "IT",
                    "Mechanical",
                    "Civil"
                ]

                edit_branch = st.selectbox(
                    "Branch",
                    branch_options,
                    index=(
                        branch_options.index(selected["branch"])
                        if selected["branch"] in branch_options
                        else 0
                    )
                )

                year_options = [
                    "1st Year",
                    "2nd Year",
                    "3rd Year",
                    "4th Year"
                ]

                edit_year = st.selectbox(
                    "Year",
                    year_options,
                    index=(
                        year_options.index(selected["year"])
                        if selected["year"] in year_options
                        else 0
                    )
                )

                edit_semester = st.selectbox(
                    "Semester",
                    SEMESTERS,
                    index=(
                        SEMESTERS.index(selected["semester"])
                        if selected["semester"] in SEMESTERS
                        else 0
                    )
                )

                save_student = st.form_submit_button("Save Changes")

                if save_student:

                    execute("""
                        UPDATE students
                        SET name = ?, branch = ?, year = ?, semester = ?
                        WHERE id = ?
                    """, (
                        edit_name.strip(),
                        edit_branch,
                        edit_year,
                        edit_semester,
                        edit_id
                    ))

                    st.success("Student details updated.")
                    st.rerun()


# --------------------------------------------------
# SUBJECT MANAGEMENT
# --------------------------------------------------

elif page == "Subject Management":

    st.title("📚 Subject Management")

    current_subjects = subjects_df()

    st.dataframe(
        current_subjects,
        width="stretch",
        hide_index=True
    )

    with st.form("add_subject_form"):

        subject_name = st.text_input("New Subject Name")

        add_subject = st.form_submit_button("Add Subject")

        if add_subject:

            if not subject_name.strip():
                st.error("Enter a subject name.")

            else:
                try:
                    execute(
                        "INSERT INTO subjects(name) VALUES (?)",
                        (subject_name.strip(),)
                    )

                    st.success("Subject added.")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("This subject already exists.")

    current_subjects = subjects_df()

    if not current_subjects.empty:

        selected_subject = st.selectbox(
            "Select subject to delete",
            current_subjects["id"].tolist(),
            format_func=lambda value: current_subjects.loc[
                current_subjects["id"] == value, "name"
            ].iloc[0]
        )

        if st.button("Delete Subject"):

            used_count = read_df(
                "SELECT COUNT(*) AS total FROM marks WHERE subject_id = ?",
                (selected_subject,)
            )["total"].iloc[0]

            if used_count:
                st.error(
                    "This subject has marks recorded. "
                    "Remove its marks before deleting the subject."
                )

            else:
                execute(
                    "DELETE FROM subjects WHERE id = ?",
                    (selected_subject,)
                )

                st.success("Subject deleted.")
                st.rerun()


# --------------------------------------------------
# EXAM MANAGEMENT
# --------------------------------------------------

elif page == "Exam Management":

    st.title("📝 Exam Management")
    st.subheader("Examination Schedule")

    exams = exams_df()

    st.dataframe(
        exams.rename(columns={
            "name": "Exam",
            "semester": "Semester",
            "exam_date": "Exam Date",
            "result_date": "Result Date",
            "status": "Exam Status",
            "result_status": "Result Status"
        }),
        width="stretch",
        hide_index=True
    )

    st.subheader("Add Examination")

    with st.form("add_exam_form"):

        exam_name = st.text_input("Exam Name")
        exam_semester = st.selectbox("Semester", SEMESTERS)

        exam_date = st.date_input(
            "Exam Date",
            value=pd.Timestamp("2026-10-10").date()
        )

        result_date = st.date_input(
            "Result Date",
            value=pd.Timestamp("2026-10-18").date()
        )

        add_exam = st.form_submit_button("Add Examination")

        if add_exam:

            if not exam_name.strip():
                st.error("Enter an exam name.")

            elif result_date < exam_date:
                st.error("Result date cannot be earlier than exam date.")

            else:
                try:
                    execute("""
                        INSERT INTO exams
                        (name, semester, exam_date, result_date,
                         status, result_status)
                        VALUES (?, ?, ?, ?, 'Completed', 'Published')
                    """, (
                        exam_name.strip(),
                        exam_semester,
                        str(exam_date),
                        str(result_date)
                    ))

                    st.success("Examination added.")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error(
                        "An examination with this name already exists "
                        "for the selected semester."
                    )

    st.subheader("Update Examination")

    exams = exams_df()

    if not exams.empty:

        exam_id = st.selectbox(
            "Choose examination",
            exams["id"].tolist(),
            format_func=lambda value: (
                exams.loc[exams["id"] == value, "name"].iloc[0]
                + " | "
                + exams.loc[exams["id"] == value, "semester"].iloc[0]
            )
        )

        chosen_exam = exams[
            exams["id"] == exam_id
        ].iloc[0]

        with st.form("update_exam_form"):

            updated_name = st.text_input(
                "Exam Name",
                value=chosen_exam["name"]
            )

            updated_semester = st.selectbox(
                "Semester",
                SEMESTERS,
                index=(
                    SEMESTERS.index(chosen_exam["semester"])
                    if chosen_exam["semester"] in SEMESTERS
                    else 0
                )
            )

            updated_exam_date = st.date_input(
                "Exam Date",
                value=pd.to_datetime(
                    chosen_exam["exam_date"]
                ).date()
            )

            updated_result_date = st.date_input(
                "Result Date",
                value=pd.to_datetime(
                    chosen_exam["result_date"]
                ).date()
            )

            update_exam = st.form_submit_button(
                "Save Examination Changes"
            )

            if update_exam:

                if updated_result_date < updated_exam_date:
                    st.error(
                        "Result date cannot be earlier than exam date."
                    )

                else:
                    execute("""
                        UPDATE exams
                        SET name = ?, semester = ?,
                            exam_date = ?, result_date = ?,
                            status = 'Completed',
                            result_status = 'Published'
                        WHERE id = ?
                    """, (
                        updated_name.strip(),
                        updated_semester,
                        str(updated_exam_date),
                        str(updated_result_date),
                        exam_id
                    ))

                    st.success("Examination updated.")
                    st.rerun()


# --------------------------------------------------
# MARKS ENTRY
# --------------------------------------------------

elif page == "Marks Entry":

    st.title("✍️ Marks Entry")

    students = students_df()
    subjects = subjects_df()
    exams = exams_df()

    if (
        students.empty
        or subjects.empty
        or exams.empty
    ):

        st.warning(
            "Add students, subjects and examinations first."
        )

    else:

        with st.form("marks_entry_form"):

            selected_student = st.selectbox(
                "Student",
                students["id"].tolist(),
                format_func=lambda value: student_label(
                    value, students
                )
            )

            student_semester = students.loc[
                students["id"] == selected_student,
                "semester"
            ].iloc[0]

            semester_exams = exams[
                exams["semester"] == student_semester
            ]

            selected_subject = st.selectbox(
                "Subject",
                subjects["id"].tolist(),
                format_func=lambda value: subjects.loc[
                    subjects["id"] == value, "name"
                ].iloc[0]
            )

            if semester_exams.empty:
                st.warning(
                    "No examination is available for this semester."
                )
                selected_exam = None

            else:
                selected_exam = st.selectbox(
                    "Examination",
                    semester_exams["id"].tolist(),
                    format_func=lambda value: (
                        semester_exams.loc[
                            semester_exams["id"] == value, "name"
                        ].iloc[0]
                        + " | "
                        + semester_exams.loc[
                            semester_exams["id"] == value, "exam_date"
                        ].iloc[0]
                    )
                )

            obtained = st.number_input(
                "Marks Obtained",
                min_value=0.0,
                max_value=1000.0,
                value=0.0,
                step=1.0
            )

            maximum = st.number_input(
                "Maximum Marks",
                min_value=1.0,
                max_value=1000.0,
                value=100.0,
                step=1.0
            )

            save_marks = st.form_submit_button("Save Marks")

            if save_marks:

                if selected_exam is None:
                    st.error("Select a valid examination.")

                elif obtained > maximum:
                    st.error(
                        "Marks obtained cannot exceed maximum marks."
                    )

                else:
                    execute("""
                        INSERT INTO marks
                        (student_id, subject_id, exam_id, marks, max_marks)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(student_id, subject_id, exam_id)
                        DO UPDATE SET
                            marks = excluded.marks,
                            max_marks = excluded.max_marks
                    """, (
                        selected_student,
                        selected_subject,
                        selected_exam,
                        obtained,
                        maximum
                    ))

                    st.success("Marks saved successfully.")
                    st.rerun()

    st.subheader("Recorded Marks")

    st.dataframe(
        read_df("""
            SELECT
                s.name AS Student,
                s.branch AS Branch,
                s.semester AS Semester,
                sub.name AS Subject,
                e.name AS Examination,
                m.marks AS Marks,
                m.max_marks AS Maximum,
                e.exam_date AS Exam_Date,
                e.result_date AS Result_Date,
                e.result_status AS Result_Status
            FROM marks m
            JOIN students s ON s.id = m.student_id
            JOIN subjects sub ON sub.id = m.subject_id
            JOIN exams e ON e.id = m.exam_id
            ORDER BY s.name, e.exam_date, sub.name
        """),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# PERFORMANCE ANALYSIS
# --------------------------------------------------

elif page == "Performance Analysis":

    st.title("📊 Performance Analysis")

    data = performance_df()

    branch_options = (
        ["All"]
        + sorted(data["branch"].dropna().unique().tolist())
    )

    semester_options = (
        ["All"]
        + sorted(data["semester"].dropna().unique().tolist())
    )

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        selected_branch = st.selectbox(
            "Filter by Branch",
            branch_options
        )

    with filter_col2:
        selected_semester = st.selectbox(
            "Filter by Semester",
            semester_options
        )

    filtered = data.copy()

    if selected_branch != "All":
        filtered = filtered[
            filtered["branch"] == selected_branch
        ]

    if selected_semester != "All":
        filtered = filtered[
            filtered["semester"] == selected_semester
        ]

    if filtered.empty:

        st.info(
            "No student records match the selected filters."
        )

    else:

        a, b, c = st.columns(3)

        a.metric("Students", len(filtered))

        b.metric(
            "Average Percentage",
            f'{filtered["percentage"].mean():.1f}%'
        )

        c.metric(
            "Highest Percentage",
            f'{filtered["percentage"].max():.1f}%'
        )

        st.plotly_chart(
            px.bar(
                filtered.sort_values(
                    "percentage", ascending=False
                ),
                x="name",
                y="percentage",
                color="grade",
                text_auto=".1f",
                range_y=[0, 100],
                title="Student Performance"
            ),
            width="stretch"
        )

        st.plotly_chart(
            px.scatter(
                filtered,
                x="semester",
                y="percentage",
                color="branch",
                hover_name="name",
                range_y=[0, 100],
                title="Semester and Percentage Comparison"
            ),
            width="stretch"
        )

        st.dataframe(
            filtered[
                [
                    "name",
                    "branch",
                    "year",
                    "semester",
                    "percentage",
                    "grade"
                ]
            ],
            width="stretch",
            hide_index=True
        )


# --------------------------------------------------
# SEMESTER-WISE GRADES
# --------------------------------------------------

elif page == "Semester-wise Grades":

    st.title("🎓 Semester-wise Grade Report")

    data = performance_df()

    selected_semester = st.selectbox(
        "Select Semester",
        sorted(data["semester"].unique().tolist())
    )

    selected_data = data[
        data["semester"] == selected_semester
    ].copy()

    st.subheader(
        f"Semester {selected_semester} Results"
    )

    selected_data["Result"] = selected_data["grade"].apply(
        lambda grade: "Pass" if grade != "F" else "Fail"
    )

    st.dataframe(
        selected_data[
            [
                "name",
                "branch",
                "year",
                "semester",
                "percentage",
                "grade",
                "Result"
            ]
        ].rename(columns={
            "name": "Student",
            "branch": "Branch",
            "year": "Year",
            "semester": "Semester",
            "percentage": "Percentage",
            "grade": "Grade"
        }),
        width="stretch",
        hide_index=True
    )

    published_exams = exams_df()

    published_exams = published_exams[
        published_exams["semester"] == selected_semester
    ]

    st.subheader("Published Examination Results")

    st.dataframe(
        published_exams[
            [
                "name",
                "exam_date",
                "result_date",
                "status",
                "result_status"
            ]
        ].rename(columns={
            "name": "Examination",
            "exam_date": "Exam Date",
            "result_date": "Result Date",
            "status": "Exam Status",
            "result_status": "Result Status"
        }),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# REPORTS
# --------------------------------------------------

elif page == "Reports":

    st.title("📄 Academic Reports")

    data = performance_df()

    st.subheader("Complete Student Report")

    st.dataframe(
        data,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "⬇️ Download Complete Student Report",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name="student_grade_report.csv",
        mime="text/csv"
    )

    st.subheader("Semester Report")

    selected_semester = st.selectbox(
        "Select Semester",
        sorted(data["semester"].unique().tolist()),
        key="semester_report_select"
    )

    semester_report = data[
        data["semester"] == selected_semester
    ]

    st.dataframe(
        semester_report,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "⬇️ Download Semester Report",
        data=semester_report.to_csv(index=False).encode("utf-8"),
        file_name=f"semester_{selected_semester}_report.csv",
        mime="text/csv"
    )

    st.subheader("Examination Schedule and Result Dates")

    exam_report = exams_df()

    st.dataframe(
        exam_report,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "⬇️ Download Examination Report",
        data=exam_report.to_csv(index=False).encode("utf-8"),
        file_name="examination_report.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# GRADE SETTINGS
# --------------------------------------------------

elif page == "Grade Settings":

    st.title("⚙️ Grade Settings")

    current_students = students_df()

    st.subheader("Current Student Grade Allocation")

    st.dataframe(
        current_students[
            [
                "name",
                "branch",
                "year",
                "semester",
                "percentage",
                "grade"
            ]
        ].rename(columns={
            "name": "Student",
            "branch": "Branch",
            "year": "Year",
            "semester": "Semester",
            "percentage": "Percentage",
            "grade": "Grade"
        }),
        width="stretch",
        hide_index=True
    )

    st.subheader("Update Student Grade")

    if not current_students.empty:

        selected_id = st.selectbox(
            "Select Student",
            current_students["id"].tolist(),
            format_func=lambda value: student_label(
                value, current_students
            )
        )

        current_row = current_students[
            current_students["id"] == selected_id
        ].iloc[0]

        grade_options = [
            "O", "A+", "A", "B+", "B", "C", "D", "E", "F"
        ]

        with st.form("update_grade_form"):

            new_grade = st.selectbox(
                "Grade",
                grade_options,
                index=(
                    grade_options.index(current_row["grade"])
                    if current_row["grade"] in grade_options
                    else 8
                )
            )

            new_percentage = st.number_input(
                "Percentage",
                min_value=0.0,
                max_value=100.0,
                value=float(current_row["percentage"]),
                step=0.5
            )

            save_grade = st.form_submit_button("Update Grade")

            if save_grade:

                execute("""
                    UPDATE students
                    SET grade = ?, percentage = ?
                    WHERE id = ?
                """, (
                    new_grade,
                    new_percentage,
                    selected_id
                ))

                st.success("Student grade updated.")
                st.rerun()

    st.info(
        "Grade allocation can be updated from this section. "
        "Confirm the applicable academic grading rules before "
        "publishing results."
    )


st.sidebar.divider()
st.sidebar.caption("Student Grade Analyzer")
