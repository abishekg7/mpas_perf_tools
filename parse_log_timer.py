#!/usr/bin/env python3
"""
Parse MPAS timer table (from log.atmosphere.*.out) into structured rows.

Usage:
  python parse_timer_table.py inputfile [--json out.json] [--csv out.csv]

If no output file is given it prints JSON to stdout.
"""
import re
import sys
import json
import argparse
import csv
from collections import deque
from datetime import datetime

ROW_RE = re.compile(
r'\s*(\d+)\s+([A-Za-z0-9_\[\]\s]+)\s+(\d+\.\d+)\s+(\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+'
)

def parse_table_lines(lines):
    # Find header line
    header_idx = None
    for i, ln in enumerate(lines):
        if 'timer_name' in ln and 'total' in ln and 'calls' in ln:
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("Could not find timer table header ('timer_name'/'total'/'calls')")

    #rows = []
    return_dict = {}
    for ln in lines[header_idx+1:]:
        ln = ln.rstrip('\n')
        
        if not ln.strip():
            # blank line might indicate end of table
            break
        #print(f'Processing line: {ln}')
        m = ROW_RE.search(ln)
        if not m:
            # If the line doesn't match, stop scanning (we likely reached the end of the table).
            # Alternatively, continue to try to be tolerant:
            # continue
            break
        
        
        name = m.group(2).strip().replace('[', '').replace(']', '').replace(' ', '_')
        #print(f'Parsed name: {name}')
        
        avg = float(m.group(7))
        #print(f'avg: {avg}')
        
        # Timer names were changed in newer MPAS versions
        name = 'rrtmg_swrad' if name == 'RRTMG_sw' else name
        name = 'rrtmg_lwrad' if name == 'RRTMG_lw' else name

        return_dict[name] = avg
    return return_dict


def parse_machine_run_info(filetext):

    dt_str = re.search("\s+Opened\s*at\s*([0-9/]+)\s*([0-9:]+)\s*", filetext)
    date_obj = datetime.strptime(dt_str.group(1)+' '+dt_str.group(2),'%Y/%m/%d %H:%M:%S')

    target = re.search("\s+Build\s*target:\s*(\w+)\s*", filetext)
    if target is not None:
        target = target.group(1).strip()
    precision = re.search("\s+Default\s*real\s*precision:\s*(\w+)\s*", filetext)
    if precision is not None:
        precision = precision.group(1).strip()
    mpas_version = re.search("\s+Output\s*from\s*\'git.*dirty\':\s*([A-Za-z0-9-.]+)\s*", filetext)
    if mpas_version is not None:
        mpas_version = mpas_version.group(1).strip()
    mpi_tasks = re.search("\s+MPI\s*task\s*count:\s*(\d+)\s*", filetext)
    if mpi_tasks is not None:
        mpi_tasks = int(mpi_tasks.group(1).strip())
    openacc_support = re.search("\s+OpenACC\s*support:\s*(\w+)\s*", filetext)
    openmp_support = re.search("\s+OpenMP\s*support:\s*(\w+)\s*", filetext)

    device = None
    num_gpus = None
    device_name = None
    num_threads = 1
    num_nodes = 1

    if openacc_support is not None:
        if openacc_support.group(1).strip() == 'yes':
            device = 'GPU'
            num_gpus = mpi_tasks        
            device_name = re.search("\s+Device\s*name:\s*(.+)", filetext)
            if device_name is not None:
                device_name = device_name.group(1).strip()
        else:
            device = 'CPU'
            num_gpus = 0
            device_name = 'CPU'

    if openmp_support is not None and openmp_support.group(1).strip() == 'yes':
        omp_threads = re.search("\s*OMP_NUM_THREADS\s*=\s*(\d+)\s*", filetext)
        if omp_threads is not None:
            num_threads = int(omp_threads.group(1).strip())
        else:
            num_threads = None


    nCells = re.search("\s*[-]+\s*reading.+\s*nCells\s*=\s*(\d+)\s*", filetext)
    if nCells is not None:
        nCells = int(nCells.group(1).strip())
    nVertlevels = re.search("\s*nVertLevels\s*=\s*(\d+)\s*", filetext)
    if nVertlevels is not None:
        nVertlevels = int(nVertlevels.group(1).strip())

    return {'compiler': target, 'precision': precision, 'mpas_version': mpas_version,
             'num_ranks': mpi_tasks, 'device_type': device, 'num_gpus': num_gpus,
                'num_threads': num_threads, 'num_nodes': num_nodes, 'date': date_obj,
               'device_name': device_name, 'nCells': nCells, 'nVertlevels': nVertlevels}



def main():
    p = argparse.ArgumentParser(description="Parse MPAS timer table into JSON/CSV")
    p.add_argument('infile', help='Input log file to parse')
    p.add_argument('--json', '-j', help='Write JSON output to this file (optional)')
    p.add_argument('--csv', '-c', help='Write CSV output to this file (optional)')
    p.add_argument('--tail', type=int, default=100,
                   help='Only consider the last N lines of the input file when searching for the table (default: 100)')
    args = p.parse_args()

    # Read only the last `tail` lines from the file to limit parsing scope
    with open(args.infile, 'r') as fh:
        lines = list(deque(fh, maxlen=args.tail))

    try:
        rows = parse_table_lines(lines)
    except ValueError as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(2)

    if args.json:
        with open(args.json, 'w') as out:
            json.dump(rows, out, indent=2)
    if args.csv:
        # write CSV with header in fixed order
        with open(args.csv, 'w', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=['index','timer_name','total','calls','min','max','avg','pct_tot','pct_par','par_eff'])
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
    if not args.json and not args.csv:
        print(json.dumps(rows, indent=2))

if __name__ == '__main__':
    main()