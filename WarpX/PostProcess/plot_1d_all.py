#!/usr/bin/env python3

import sys
import os

import matplotlib.pyplot as plt
import yt
import numpy as np
import argparse
from unyt import matplotlib_support
import postprocess_functions_1d as pp

# User's Input
yt.set_log_level(50) # Disable logging

parser = argparse.ArgumentParser(description="Process user data.")
parser.add_argument("--input", default='warpx_used_inputs', help="WarpX Input File")
parser.add_argument("--dir", default="./", help="Location of run")
parser.add_argument("--name", default="Fig1D", help="Name of Case")

args = parser.parse_args()

case_inputs = args.input
this_case_path = os.path.join(args.dir, case_inputs)

diags_path = os.path.join(args.dir, 'diags/')
# Check to see if ./diags exists
if not os.path.isdir(diags_path):
    raise RuntimeError("No Diags folder created!!")

# Find diag for TimeAveraged and Boundary Scraping from warpx_used_inputs
diag_timeAveraged, diag_full, diag_scraping = pp.get_diag_prefixes(this_case_path)

# Plot Particle Data
pp.plot_particle_data(this_case_path, diags_path, diag_full, args.name)
# Plot Time Averaged Field Data
pp.plot_field_data(this_case_path, diags_path, diag_full, args.name, False)
# Plot Instantaneous Field Data
pp.plot_field_data(this_case_path, diags_path, diag_timeAveraged, args.name +"_TimeAve", True)
# Plot Scrape data
pp.plot_scrape_data(this_case_path, os.path.join(diags_path, diag_scraping), args.name)