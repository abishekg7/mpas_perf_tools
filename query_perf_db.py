import sqlite3
import sys
from datetime import datetime, timedelta
import math
import ast
import statistics as st
import click
from prettytable import PrettyTable
from prettytable import from_db_cursor


machine_choices = click.Choice(['derecho', 'casper', 'eris'])
device_type_choices = click.Choice(['cpu', 'gpu'])
device_name_choices = click.Choice(['CPU', 'V100', 'A100'])


def create_connection(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file)
        print(f"Connected to SQLite database: {db_file}")
    except sqlite3.Error as e:
        print(e)
    return conn


def query(conn, timer, case, machine, compiler, device_name, device_type, mpas_version):
    """Query all fields from the perf_data table for the last 5 days and report the average."""
    try:
        cursor = conn.cursor()
        
        sql_where = []
        sql_select = []
        sql_select.extend([
            'runs.date', 'runs.mpas_version', 'runs.machine',
            'runs.compiler', 'runs.device_type', 'runs.device_name',
            'runs.num_nodes', 'runs.num_ranks', 'runs.num_threads',
            'runs.num_gpus', 'runs.precision', 'runs.compiler_version',
            'cases.case_name', 'timers.timer_name',
            'timing.avg_time', 'timing.stdev_time'
        ])
        sql_where = []

        print(sql_select)
        
        args = []
        if timer:
            sql_where.append('timers.timer_name = ?')
            sql_select.remove('timers.timer_name')
            args.append(timer.lower())
        if case:
            sql_where.append('cases.case_name = ?')
            sql_select.remove('cases.case_name')
            args.append(case.lower())
        if machine:
            sql_where.append('runs.machine = ?')
            sql_select.remove('runs.machine')
            args.append(machine.lower())
        if compiler:
            sql_where.append('runs.compiler = ?')
            sql_select.remove('runs.compiler')
            args.append(machine.lower())
        if device_type:
            print(f"Device specified: {device_type}")
            sql_where.append('runs.device_type = ?')
            sql_select.remove('runs.device_type')
            args.append(device_type.upper())

        if not sql_where:
            sql_where.append("1 = 1")  # always true

        sql_query = (
            #"SELECT runs.run_id, runs.date, runs.mpas_version, timers.timer_name, timing.avg_time, timing.stdev_time "
            f"SELECT {', '.join(sql_select)} "
            "FROM runs "
            "INNER JOIN timing ON runs.run_id = timing.run_id "
            "INNER JOIN timers ON timing.timer_id = timers.timer_id "
            "INNER JOIN cases ON cases.case_id = runs.case_id "
            f"WHERE {' AND '.join(sql_where)}"
        )

       
        print(sql_query)
        print(args)

        cursor.execute(sql_query, args)
       

        # cursor.execute("""
        #     SELECT runs.run_id, runs.date, timers.timer_name, timing.avg_time, timing.stdev_time
        #     FROM runs inner join timing on runs.run_id = timing.run_id
        #     inner join timers on timing.timer_id = timers.timer_id
        #     inner join cases on cases.case_id = runs.case_id
        #     WHERE runs.date >= ?
        # """, (five_days_ago,))
        #rows = cursor.fetchall()
        col_names = list(map(lambda x: x[0], cursor.description))
        print(col_names)
        mytable = from_db_cursor(cursor)
        print(mytable)
        # if rows:
        #     print(rows)
        #     #avg_times = [row[col_names.index('avg_time')] for row in rows]
        #     #var_times = [row[col_names.index('stdev_time')]**2 for row in rows]
        #     #overall_avg_time = sum(avg_times) / len(avg_times)
        #     #overall_stdev_time = math.sqrt(sum(var_times) / len(avg_times))
        #     #print(f"Average mean, std_dev for the last 5 days: {overall_avg_time} {overall_stdev_time}")
        # else:
        #     print("No data found for the last 5 days.")
        
        cursor.close()
    except sqlite3.Error as e:
        print(e)    


def print_last_five_days(conn):
    """Query all fields from the perf_data table for the last 5 days and report the average."""
    try:
        cursor = conn.cursor()
        five_days_ago = (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute("""
            SELECT runs.run_id, runs.date, timers.timer_name, timing.avg_time, timing.stdev_time
            FROM runs inner join timing on runs.run_id = timing.run_id
            inner join timers on timing.timer_id = timers.timer_id
            WHERE runs.date >= ?
        """, (five_days_ago,))
        rows = cursor.fetchall()
        col_names = list(map(lambda x: x[0], cursor.description))
        
        if rows:
            print(rows)
            #avg_times = [row[col_names.index('avg_time')] for row in rows]
            #var_times = [row[col_names.index('stdev_time')]**2 for row in rows]
            #overall_avg_time = sum(avg_times) / len(avg_times)
            #overall_stdev_time = math.sqrt(sum(var_times) / len(avg_times))
            #print(f"Average mean, std_dev for the last 5 days: {overall_avg_time} {overall_stdev_time}")
        else:
            print("No data found for the last 5 days.")
        
        cursor.close()
    except sqlite3.Error as e:
        print(e)    

def query_avg_time(conn, testcase, machine, device, compiler):
    """Query the avg_time from the perf_data table for the last 5 days and report the average."""
    try:
        cursor = conn.cursor()
        five_days_ago = (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute("""
            SELECT * FROM perf_data
            WHERE date >= ? AND testcase = ? AND machine = ? AND device = ? AND compiler = ?
        """, (five_days_ago,testcase, machine, device, compiler))
        rows = cursor.fetchall()
        col_names = list(map(lambda x: x[0], cursor.description))
        if rows:
            print(rows)
            avg_times = [row[col_names.index('avg_time')] for row in rows]
            var_times = [row[col_names.index('stdev_time')]**2 for row in rows]
            overall_avg_time = sum(avg_times) / len(avg_times)
            overall_stdev_time = math.sqrt(sum(var_times) / len(avg_times))
            print(f"Average mean, std_dev for the last 5 days: {overall_avg_time} {overall_stdev_time}")
        else:
            print("No data found for the last 5 days.")
        
        cursor.close()

        return [overall_avg_time, overall_stdev_time]
    except sqlite3.Error as e:
        print(e)

def compare_to_ref(conn, testcase, machine, device, compiler, avg_time, stdev_time):

    [mean_ref, stdev_ref] = query_avg_time(conn, testcase, machine, device, compiler)

    if avg_time > mean_ref + 2 * stdev_ref:
        print(f"Performance regression detected for {testcase} on {machine} using {device} with {compiler}.")

@click.command()
@click.argument('action', required=True, type=click.Choice(['compare_to_ref', 'ls'], case_sensitive=False))
@click.argument('db_file', required=True, type=click.Path(exists=True))
@click.option('-c','--case',  help='Machine')
@click.option('-t','--timer', help='Machine')
@click.option('-m','--machine',  type=machine_choices, help='Machine')
@click.option('-d','--device-type',  type=device_type_choices, help='Device type')
@click.option('-e','--device-name',  type=device_name_choices, help='Device name')
@click.option('-v','--mpas-version', help='Mpas version starting with v')
@click.option('-b','--compiler', help='compiler')
def main(action, db_file, case, timer, machine, device_type, device_name, mpas_version, compiler):
    # Create a database connection
    conn = create_connection(db_file)

    if conn is not None:
        if action == "compare_to_ref":
            #compare_to_ref(conn, testcase, machine, device, compiler, avg_time, stdev_time)
            print("compare_to_ref function not fully implemented yet.")
        elif action == "ls":
            #print_last_five_days(conn)
            query(conn, timer=timer, case=case, machine=machine, device_name=device_name,
                   device_type=device_type, mpas_version=mpas_version, compiler=compiler)
        else:
            print(f"Unknown action: {action}")
        
        # Close the connection
        conn.close()
    else:
        print("Error! Cannot create the database connection.")

if __name__ == '__main__':
    
    main()