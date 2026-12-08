#!/usr/bin/env python3

import sys
import os

import pandas as pd 
import matplotlib.pyplot as plt
import yt
import numpy as np
from unyt import matplotlib_support
from openpmd_viewer import OpenPMDTimeSeries
import postprocess_functions_1d as pp

## Bulk Export a sweep of runs in different folders

# User's Input
yt.set_log_level(50) # Disable logging

cases_path = sys.argv[1]
files_in   = os.listdir(cases_path)  
files_in.sort() 

if len(sys.argv) > 2:
    files_in = [sys.argv[2]]

case_inputs = 'warpx_used_inputs'

pnult_time_ave = True # Use second to Last Time-Averaged data (because bad data in last one from a WarpX Bug)

# Cycle through scenarios
for count, val in enumerate(files_in):
    # Skip if not a directory
    this_case_path = os.path.join(cases_path, val)
    if os.path.isdir(this_case_path) == False:
        continue

    case_name = val

    diags_path = os.path.join(this_case_path, 'diags/')

    # Skip if ./diags does not exist (no outputs)
    if not os.path.isdir(diags_path):
        continue

    this_case_inputs = os.path.join(this_case_path, case_inputs)

    # Find diag for TimeAveraged and Boundary Scraping from warpx_used_inputs
    diag_timeAveraged, diag_full, diag_scraping = pp.get_diag_prefixes(this_case_inputs)

    print(os.path.join(diags_path, diag_scraping))
    # Export Scraping Data
    scrape_output_file = f"{case_name}_scrape"
    if not os.path.isfile(os.path.join(cases_path, f'{scrape_output_file}.csv')):
        pp.extract_scrape_data(this_case_inputs, os.path.join(diags_path, diag_scraping), scrape_output_file)

    # Export Time Averaged Field Data
    tafields_output_file = f"{case_name}_timeAve_fields"
    if not os.path.isfile(os.path.join(cases_path, f'{tafields_output_file}.csv')):
        pp.extract_timeAveraged_field_data(this_case_inputs, diags_path, diag_timeAveraged, tafields_output_file, pnult_time_ave)

    # Export Time Averaged Field Data
    vel_output_file = f"{case_name}_instant_vel"
    if not os.path.isfile(os.path.join(cases_path, f'{vel_output_file}.csv')):    
        try:
            pp.extract_vel_data(this_case_inputs, diags_path, diag_full, vel_output_file)
        except Exception as e:
            print(e)