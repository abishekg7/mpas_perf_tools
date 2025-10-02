import sqlite3
import sys

def create_connection(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file, isolation_level=None)
        print(f"Connected to SQLite database: {db_file}")
    except sqlite3.Error as e:
        print(e)
    return conn

def create_table(conn):
    """Create a table in the SQLite database."""
    try:
        cursor = conn.cursor()
        cursor.execute("BEGIN TRANSACTION;")

        create_timers_tbl = """ CREATE TABLE IF NOT EXISTS timers (
                                timer_id integer  PRIMARY KEY AUTOINCREMENT,
                                timer_name text NOT NULL
                            ); """
        
        cursor.execute(create_timers_tbl)
        print("Table timers created successfully")

        create_case_tbl = """ CREATE TABLE IF NOT EXISTS cases (
                                case_id integer  PRIMARY KEY AUTOINCREMENT,
                                case_name text NOT NULL,
                                domain text NOT NULL,
                                num_cells integer NOT NULL,
                                vertical_grid integer NOT NULL,
                                physics text NOT NULL,
                                time_steps integer NOT NULL
                            ); """
        
        cursor.execute(create_case_tbl)


        create_runs_tbl = """ CREATE TABLE IF NOT EXISTS runs (
                                run_id integer  PRIMARY KEY AUTOINCREMENT,
                                date text DEFAULT CURRENT_TIMESTAMP,
                                case_id integer NOT NULL,
                                machine text NOT NULL,
                                device_type text NOT NULL,
                                device_name text NOT NULL,
                                compiler text NOT NULL,
                                compiler_version text,
                                mpas_version text NOT NULL,
                                precision text NOT NULL,
                                num_nodes integer NOT NULL,
                                num_ranks integer NOT NULL,
                                num_threads integer,
                                num_gpus integer NOT NULL,
                                FOREIGN KEY (case_id) REFERENCES cases (case_id)
                                ON DELETE CASCADE ON UPDATE NO ACTION
                                CONSTRAINT uniq_run UNIQUE (date,case_id,machine)
                            ); """
        
        cursor.execute(create_runs_tbl)

        

        create_timings_tbl = """ CREATE TABLE IF NOT EXISTS timing (
                                run_id integer NOT NULL,
                                timer_id integer NOT NULL,
                                min_time real NOT NULL,
                                max_time real NOT NULL,
                                avg_time real NOT NULL,
                                stdev_time real NOT NULL,
                                PRIMARY KEY (run_id, timer_id),
                                FOREIGN KEY (run_id)  REFERENCES runs (run_id) 
                                ON DELETE CASCADE ON UPDATE NO ACTION,
                                FOREIGN KEY (timer_id) REFERENCES timers (timer_id) 
                                ON DELETE CASCADE  ON UPDATE NO ACTION
                            ); """
        #cursor = conn.cursor()
        conn.commit()
        cursor.execute(create_timings_tbl)
        print("Table created successfully")
    except sqlite3.Error as e:
        conn.rollback()
        print(e)


def main(db_file):

    # Create a database connection
    conn = create_connection(db_file)

    if conn is not None:
        # Create table
        create_table(conn)

        # Close the connection
        conn.close()
    else:
        print("Error! Cannot create the database connection.")

if __name__ == '__main__':
    if len(sys.argv) < 1:
        print("Usage: python create_perf_stats_db.py <db_file>")
    else:
        db_file = sys.argv[1]        
        main(db_file)