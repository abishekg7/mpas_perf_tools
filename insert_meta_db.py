import sqlite3
import sys
from parse_log_timer import parse_table_lines

def create_connection(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file, isolation_level=None)
        print(f"Connected to SQLite database: {db_file}")
    except sqlite3.Error as e:
        print(e)
    return conn

def insert_timer_names(conn, timer_dict):
    """Insert common metadata."""
    try:

        data = ''
        sql_insert_data = """ INSERT INTO timers (timer_name)
                            VALUES (?);"""
        cursor = conn.cursor()
        cursor.execute("BEGIN TRANSACTION;")
        for timer in timer_dict.keys():
            #print(f"Inserting timer: {timer}")
            data = (timer,)
            cursor.execute(sql_insert_data, data)
        conn.commit()
        print("Timer names inserted successfully")

    except sqlite3.Error as e:
        conn.rollback()
        print(e)


def insert_cases(conn):
    """Insert common metadata."""
    try:

        cases = [
            ('global_real_120km', 'global', 40962, 55, 'convection_permitting', 40),
            ('global_real_60km', 'global', 163842, 55, 'convection_permitting', 40),
            ('global_real_48km', 'global', 256002, 55, 'convection_permitting', 40),
            ('global_real_30km', 'global', 655362, 55, 'convection_permitting', 40),
            ('global_real_24km', 'global', 1024002, 55, 'convection_permitting', 40),
            ('global_real_15km', 'global', 2621442, 55, 'convection_permitting', 40),
            ('lam_conus', 'conus', 156062, 55, 'convection_permitting', 60),
        ]
        sql_insert_data = (
            "INSERT INTO cases (case_name, domain, num_cells, "
            "vertical_grid, physics, time_steps) VALUES (?, ?, ?, ?, ?, ?);"
        )
        cursor = conn.cursor()
        for row in cases:
            cursor.execute(sql_insert_data, row)
        conn.commit()
        print("cases names inserted successfully")

        cursor.execute("""
            SELECT * FROM cases;
        """)
        rows = cursor.fetchall()
        
        if rows:
            print(rows)

    except sqlite3.Error as e:
        print(e)


def main(db_file, log_file_timers):

    # Create a database connection
    conn = create_connection(db_file)

    with open(log_file_timers, 'r') as fh:
        lines = list(fh)
    try:
        timer_dict = parse_table_lines(lines)
    except ValueError as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(2)

    if conn is not None:
        # Create table
        insert_timer_names(conn, timer_dict)
        insert_cases(conn)

        # Close the connection
        conn.close()
    else:
        print("Error! Cannot create the database connection.")

if __name__ == '__main__':
    if len(sys.argv) < 1:
        print("Usage: python create_perf_stats_db.py <db_file> <log_file_timers>")
    else:
        db_file = sys.argv[1]        
        log_file_timers = sys.argv[2]
        main(db_file, log_file_timers)