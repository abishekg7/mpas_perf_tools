import sqlite3
import sys
import ast
import statistics as st
import click
import enum

from parse_log_timer import parse_machine_run_info, parse_table_lines

machine_choices = click.Choice(['derecho', 'casper', 'eris'])
device_type_choices = click.Choice(['CPU', 'GPU'])
device_name_choices = click.Choice(['CPU', 'V100', 'A100'])
case_name_choices = click.Choice(['global_real_30km', 'lam_conus'])

choice_names = click.Choice(['global real', 'conus', 'regional', 'idealized'])

class MyEnum(str, enum.Enum):
    A = 1
    B = 2
    C = 3

def validate_choice(ctx, param, value):
    # Check if the passed value is an integer.
    print(f"param: {param}, value: {value}")
    try:
        index = int(value) - 1
        # Return the value at the given index.
        try:
            return choice_names[index]
        # If the index does not exist.
        except IndexError:
            click.echo('Please select a valid index.')
    # If the value is of a different type, for example, String.
    except (TypeError, ValueError):
        # Return the value if it exists in the list of choices.
        if value in choice_names:
            return value
        else:
            click.echo('Please select a valid value from the choices {}.'.format(choice_names))

    # Prompt the user for an input.
    value = click.prompt(param.prompt)
    return validate_choice(ctx, param, value)


class EnumMenuPromptFromDict(click.Option):

    def __init__(self, *args, **kwargs):
        super(EnumMenuPromptFromDict, self).__init__(*args, **kwargs)
        if 'prompt' not in kwargs:
            raise TypeError(
                "'prompt' keyword required for '{}' option".format(
                    args[0][0]))

        self.choices_dict = self.prompt
        self.prompt_menu = '\n'.join('[{}] {}'.format(i + 1, name)
                                     for i, name in enumerate(self.prompt))
        self.prompt = 'Choose from,\n{}\n{}'.format(
            self.prompt_menu, self.name)

    def prompt_for_value(self, ctx):
        """Get entered value and then validate"""
        while True:
            value = super(EnumMenuPromptFromDict, self).prompt_for_value(ctx)
            try:
                choice = int(value)
                if choice > 0:
                    return list(self.choices_dict)[choice - 1]
            except (ValueError, IndexError):
                if value in self.choices_dict:
                    return value
            click.echo('Error: {} is not a valid choice'.format(value))

    def full_process_value(self, ctx, value):
        """Convert the entered value to the value from the choices dict"""
        value = super(EnumMenuPromptFromDict, self).full_process_value(
            ctx, value)
        try:
            return self.choices_dict[value]
        except (KeyError, IndexError):
            raise click.UsageError(
                "'{}' is not a valid choice".format(value), ctx)

def create_connection(db_file):
    """Create a database connection to the SQLite database specified by db_file."""
    conn = None
    try:
        conn = sqlite3.connect(db_file, isolation_level=None)
        print(f"Connected to SQLite database: {db_file}")
    except sqlite3.Error as e:
        print(e)
    return conn


def insert_data(db_file, run_dict, perf_dict):
    """Insert data into the table."""

    sql_query_case_id = """ SELECT case_id, num_cells, vertical_grid FROM cases WHERE case_name = ?;"""

    sql_insert_run = """ INSERT INTO runs (date, case_id, machine, device_type,
                            device_name, compiler, compiler_version, mpas_version,
                            precision, num_nodes, num_ranks, num_threads, num_gpus)
                            VALUES (?, ?,?,?,?,?,?,?,?,?,?,?,?);"""
        
    sql_query_timer_id = """ SELECT timer_id FROM timers WHERE timer_name = ?;"""

    sql_insert_timing = """ INSERT INTO timing (run_id, timer_id, min_time, max_time,
                            avg_time, stdev_time) VALUES (?, ?, ?, ?, ?, ?);"""
    
    sql_insert_timer = """ INSERT INTO timers (timer_name) VALUES (?);"""

    # Create a database connection
    conn = create_connection(db_file)

    if conn is not None:
        # Insert data
        try:
            cursor = conn.cursor()
            cursor.execute("BEGIN TRANSACTION;")

            cursor.execute(sql_query_case_id, (run_dict['case_name'],))
            case_row = cursor.fetchone()
            if case_row is None:
                print("case not found in the database")
                sys.exit(1)
            case_id = case_row[0]
            num_cells = case_row[1] 
            nVertlevels = case_row[2]
            if run_dict['nCells'] != num_cells or run_dict['nVertlevels'] != nVertlevels:
                print(f"Warning: Mismatch in number of cells or vertical levels from log file and database")
                print(f"Log file nCells: {run_dict['nCells']} nVertlevels: {run_dict['nVertlevels']}")
                print(f"Database num_cells: {num_cells} vertical_grid: {nVertlevels}")
                sys.exit(1)

            run_data = (run_dict['date'], case_id, run_dict['machine'], run_dict['device_type'],
                run_dict['device_name'], run_dict['compiler'], run_dict['compiler_version'], 
                run_dict['mpas_version'], run_dict['precision'], run_dict['num_nodes'], 
                run_dict['num_ranks'], run_dict['num_threads'], run_dict['num_gpus'])

            cursor.execute(sql_insert_run, run_data)

            run_id = cursor.lastrowid
            print(f"Inserted run with run_id: {run_id}")

            for timer in perf_dict.keys():
                timer = timer.strip()
                #print(f"timer: {timer}")

                
                cursor.execute(sql_query_timer_id, (timer,))
                timer_id = cursor.fetchone()
                if timer_id is not None:
                    timer_id = timer_id[0]
                    #print(f"timer_id: {timer_id}")
                else:
                    print(f"Timer '{timer}' not found in the database")
                    click.confirm('Do you want to enter it?', abort=True)
                    cursor.execute(sql_insert_timer, (timer,))
                    timer_id = cursor.lastrowid
                    #print(f"Inserted timer '{timer}' with timer_id: {timer_id}")
                

                timing_data = (run_id, timer_id, perf_dict[timer][0], perf_dict[timer][1],
                            perf_dict[timer][2], perf_dict[timer][3])
            
                cursor.execute(sql_insert_timing, timing_data)
            
            conn.commit()
            print("Data inserted successfully")
        except sqlite3.Error as e:
            conn.rollback()
            print(e)
        
        # Close the connection
        conn.close()
    else:
        print("Error! Cannot create the database connection.")


def compute_stats(list_perf_stats):
    
    perf_dict = dict(list_perf_stats[0])
    perf_dict = dict.fromkeys( perf_dict.keys(), 0.0)
    print(perf_dict)
    
    for timer in perf_dict.keys():
        arr = [ d[timer] for d in list_perf_stats ]
        perf_dict[timer] = (min(arr),max(arr),st.mean(arr),st.pstdev(arr))

    print(perf_dict)
    #print(perf_max)
    #print(perf_avg)
    #print(perf_stdev)

    return perf_dict
    

#@click.command()
#@click.option('--machine', cls=EnumMenuPromptFromDict, prompt=machines)
#def cli(machine):
#    """The Great CLI APP"""
#    click.echo('a title: %s' % machine)



@click.command()
@click.argument('case_name', required=True, type=case_name_choices)
@click.argument('machine', required=True, type=machine_choices)
@click.argument('db_file', required=True, type=click.Path(exists=True))
@click.argument('log_files', nargs=-1, required=True, type=click.Path(exists=True))
#@click.option('-m','--machine', default='derecho', type=machine_choices, help='Machine')
@click.option('-d','--device-type', default='CPU', type=device_type_choices, help='Device type')
@click.option('-e','--device-name', default='A100', type=device_name_choices, help='Device name')
@click.option('-v','--compiler-version', help='Compiler version')
def main(case_name,machine,device_type,device_name,compiler_version,db_file, log_files):
    """ case_id: 1 - Global Real, 2 - CONUS, 3 - Regional, 4 - Idealized

        db_file: SQLite database file to store performance stats


        log_files: One or more MPAS log files to parse"""
    click.echo(f"Database file: {db_file}")
    click.echo(f"case: {case_name}")
    click.echo(f"device_type: {device_type}")
    click.echo(f"device_name: {device_name}")
    click.echo(f"machine: {machine}")
     
    if len(log_files) == 0:
        print("No log files provided.")
        sys.exit(1)
    else:    
        log_file_name = log_files[0]
        print(log_file_name)
        with open(log_file_name, 'r') as log_file:
            log_file_text = log_file.read()
        run_dict = parse_machine_run_info(log_file_text)

    if case_name is not None:
        run_dict['case_name'] = case_name

    if machine is None:
        click.echo("Machine must be provided.")
        sys.exit(1)
    else:
        run_dict['machine'] = machine

    
    run_dict['compiler_version'] = compiler_version

    print(run_dict)

    if run_dict['device_type'] is None:
        click.echo("Device type could not be determined from the log file.")
        sys.exit(1)
    if run_dict['device_name'] is None:
        click.echo("Device name could not be determined from the log file.")
        sys.exit(1)
   
    list_perf_stats = []

    for log_file_name in log_files:
        with open(log_file_name, 'r') as fh:
            lines = list(fh)
        try:
            timer_rows = parse_table_lines(lines)
            list_perf_stats.append(timer_rows)
        except ValueError as e:
            print("Error:", e, file=sys.stderr)
            sys.exit(2)

    perf_dict = compute_stats(list_perf_stats)


    insert_data(db_file, run_dict, perf_dict)


if __name__ == '__main__':

    main()
    # solution from https://stackoverflow.com/questions/72694568/how-to-convert-a-string-array-to-float-array
    #timings_arr = [ast.literal_eval(i.replace(" ", ",")) for i in timings_arr_str]
