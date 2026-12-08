#!/usr/bin/env python3
# --- Input file for particle-boundary interaction testing in RZ.
# --- This input is a simple case of reflection
# --- of one electron on the surface of a sphere.

import sys
import numpy as np
import scipy.special as sp
import scipy.constants as scc
import csv
import os

from pywarpx import callbacks, particle_containers, picmi
from pywarpx.LoadThirdParty import load_cupy

constants = picmi.constants

## Check if restarting from previous diagnostic!
restart_from = None
for _arg in sys.argv[1:]:
    if _arg.startswith("restart"):
        # List directories in diags and select newest and latest iteration
        diaglist = os.listdir("diags")
        filteredList = []
        filteredNumb = []
    
        for s in diaglist:
            # Check if starts with diagnostics name (not some other file)
            if "chk" in s:
                # Check if old
                if "." not in s:
                    filteredList.append(s)
                    filteredNumb.append(float(s[3:]))

        # Select diags file to use
        sortedNumb = np.argsort(filteredList)
        restart_from = "./diags/"+filteredList[sortedNumb[-1]]


#######################
#  Sweep Definitions
#######################
# Example is a collisional N2 case with all collisions and high emission

m_no = 28*constants.m_p # Ion Mass N_2 [kg]
gamma_i = 3.0 # Collisionless pltropic index for ions from Monroe_2025

# Input bulk flow conditions
T_e = 5000.0 # [K] Plasma Temp
source_n = 1e19 # [m^-3] Source plasma density
sigma = 1E-18 # Example collisional cross-section to base grid sizing on

# Use Debeye length to determine domain length 
lDe = np.sqrt(constants.ep0*constants.kb/constants.q_e**2/source_n*T_e ) # Debeye Length [m]
d = 30*lDe #Domain length

# Bulk flow electron frequency, used for time steps
wpe_0 = np.sqrt(source_n*constants.q_e**2/constants.m_e/constants.ep0)

# Constants for Thermionic Emission 
AR = 1.2E6 # Richardson Constant [A/m2/K2]
WF = 2.0 #[eV] Assumed Material work function

# 0 - Voltage [V] bias between wall and bulk flow
V0 = 5.0

# 1 - Tau (Te/Tw) Temperature of Free Electrons vs Wall
T_w = 1700 #[K] Set to make emission really high and severlly SCL-ed
tau = T_e/T_w

# 2 - Tau_i (Ti/Te) Rati of Ion and Electron Temperature
tau_i = 1 # Same temp as Te, MB-dist
ion_gauss = True

background_density = 1E22 # [m^-3] Background Neutral density
li = 1/background_density/sigma # Example Collisional mean-free-path

##################################
#  Derive Scenario From Definition
##################################

phi_nd = -constants.q_e*V0/constants.kb/T_e # Non-dimensional potential drop
n_se = source_n/2*(1+sp.erf(np.sqrt(-phi_nd))) # Plasma density at sheaths edge

vth_e = np.sqrt(T_e*constants.kb/constants.m_e) # [m/s] Thermal velocity of the electrons
vth_i = np.sqrt(tau_i*T_e*constants.kb/m_no) # [m/s] Thermal velocity of the ions

kappa = np.exp(phi_nd) / np.sqrt(-phi_nd*np.pi) / (1 + sp.erf(np.sqrt(-phi_nd)))
M = np.sqrt(1 / (1 + kappa) + gamma_i*tau_i * (n_se/source_n)**(gamma_i-1)) / np.sqrt(1 + np.pi*lDe/2/li)
vm_i = np.sqrt(T_e*constants.kb/m_no) * M # [m/s] Thermal velocity of the ions from Loizo methiod
flux_i = n_se * vm_i # Flux of a thermal plasma through a wall

flux_ee = AR*T_w**2*np.exp(-constants.q_e*WF/constants.kb/T_w)/constants.q_e # Emitted Electron Flux [#/m2/s]
vth_ee = np.sqrt(T_e/tau*constants.kb/constants.m_e) # [m/s] Thermal velocity of the electrons

num_particles_per_cell = 30 # [particles/cell] Number of particles per cell for the source plasma

flux_e = n_se * vth_e / np.sqrt(2*np.pi) # Flux of a thermal plasma through a wall

n_ee = flux_ee / vth_ee * np.sqrt(2*np.pi) / 2 # Estimated density of emmitted flux

wpe = np.max([wpe_0, np.sqrt(n_ee*constants.q_e**2/constants.m_e/constants.ep0)]) # Electron Plasma Frequency [Hz]
wpi = np.sqrt(source_n*constants.q_e**2/m_no/constants.ep0) # Ion Plasma Frequency [Hz]

# DSMC Stability recs
dz_col = 0.8*li
dt_col = .9*dz_col/vm_i/np.sqrt(2)

dz_tmp = np.min([0.2*lDe, dz_col]) # temp grid sizing [m]
nz = np.int64(np.ceil(d/dz_tmp/4)*4) # [cells] Number of cells in the z direction, ensuring a blocking factor of 4
dz = d/nz # Actual grid size [m]
dt = np.min([0.1/wpe, dt_col]) # time step for proper stability

t_max = np.max([1.2/wpi*2*np.pi, d/vm_i*3])*10 # set max time a bit after one ion cycle or 3 times the time ions take to traverse the domain
t_steps = np.int64(np.max([np.ceil(t_max/dt),10000])) # Get max steps, but ensure it goes long enough

particle_weight = source_n * dz / num_particles_per_cell
particle_weight_see = np.max([n_ee * dz / num_particles_per_cell,1])

diag_int = 10/wpe_0*2*np.pi # [s] 10 periods of electron oscillations for output diagnostics
diag_ave_int_t = 0.5/wpi*2*np.pi # [s] 1/2 periods of ion oscillations for averaged diagnostics

diagnostic_interval = np.int64(np.ceil(diag_int / dt)) # Period Time steps for Diagnostics
diag_ave_interval = np.int64(np.ceil(diag_ave_int_t / dt)) # Period Time steps for Diagnostics
diag_ave_interval = np.int64(np.ceil(diag_ave_interval/diagnostic_interval)*diagnostic_interval)

##########################
# numerics parameters
##########################

zmin = 0.0
zmax = d

##########################
# numerics components
##########################

grid = picmi.Cartesian1DGrid(
    number_of_cells=[nz],
    lower_bound=[zmin],
    upper_bound=[zmax],
    lower_boundary_conditions=["dirichlet"],
    upper_boundary_conditions=["dirichlet"],
    lower_boundary_conditions_particles=["absorbing"],
    upper_boundary_conditions_particles=["absorbing"],
    warpx_max_grid_size=nz,
    warpx_potential_lo_z=0.0,
    warpx_potential_hi_z=-V0,
    warpx_blocking_factor=4,
)

solver = picmi.ElectrostaticSolver(
    grid=grid, method="Multigrid", warpx_absolute_tolerance=1e-5
)

##########################
# physics components
##########################

uniform_plasma_elec = picmi.UniformDistribution(
    density=n_se,  # number of electrons per m^3
    rms_velocity=[vth_e] * 3, # rms velocity in m/s
    lower_bound=[zmin]*3,
    upper_bound=[zmax-2*lDe]*3,
)

uniform_plasma_ion = picmi.UniformDistribution(
    density=n_se,  # number of electrons per m^3
    rms_velocity=[vth_i] * 3, # rms velocity in m/s
    directed_velocity=[vm_i]*3, # m/s
    lower_bound=[zmin]*3,
    upper_bound=[zmax-2*lDe]*3,
)
uniform_zero = picmi.UniformDistribution(
    density=0.0,  # number of electrons per m^3
    rms_velocity=[ 0.0 ] * 3, # rms velocity in m/s
    lower_bound=[zmin]*3,
    upper_bound=[zmax]*3,
)

uniform_flux_plasma_elec = picmi.UniformFluxDistribution(
    flux=flux_e, # num/m2/s
    surface_flux_position=0.0,
    flux_direction=1,
    flux_normal_axis='z',
    rms_velocity=[vth_e]*3, # m/s
    gaussian_flux_momentum_distribution=True,
)

uniform_flux_plasma_ion = picmi.UniformFluxDistribution(
    flux=flux_i, # num/m2/s
    surface_flux_position=0.0,
    flux_direction=1,
    flux_normal_axis='z',
    rms_velocity=[vth_i]*3, # m/s
    directed_velocity=[vm_i]*3, # m/s
    gaussian_flux_momentum_distribution=ion_gauss,
)

uniform_flux_see = picmi.UniformFluxDistribution(
    flux=flux_ee, # num/m2/s
    surface_flux_position=d-0.0000000001,
    flux_direction=-1,
    flux_normal_axis='z',
    rms_velocity=[vth_ee]*3, # m/s
    gaussian_flux_momentum_distribution=True,
)

electrons = picmi.Species(
    particle_type="electron",
    name="electrons",
    initial_distribution=[uniform_plasma_elec, uniform_flux_plasma_elec],
    warpx_save_particles_at_zhi=1,
    warpx_save_particles_at_zlo=1,
)

ions = picmi.Species(
    particle_type="N2",
    name="ions",
    charge="q_e",
    mass=m_no,
    initial_distribution=[uniform_plasma_ion, uniform_flux_plasma_ion],
    warpx_save_particles_at_zhi=1,
    warpx_save_particles_at_zlo=1,
)

sees = picmi.Species(
    particle_type="electron",
    name="sees",
    initial_distribution=uniform_flux_see,
    warpx_save_particles_at_zhi=1,
    warpx_save_particles_at_zlo=1,
)

neut = picmi.Species(
    particle_type="N",
    name="neut",
    charge=0.0,
    mass=m_no/2,
    warpx_save_particles_at_zhi=1,
    warpx_save_particles_at_zlo=1,
)

#################################
########## COLLISIONS ###########
#################################

coul_ie = picmi.CoulombCollisions(
    name="coul_ie", species=[electrons, ions]
)
coul_is = picmi.CoulombCollisions(
    name="coul_is", species=[sees, ions]
)
coul_se = picmi.CoulombCollisions(
    name="coul_se", species=[electrons, sees]
)
coul_ii = picmi.CoulombCollisions(
    name="coul_ii", species=[ions, ions]
)
coul_ss = picmi.CoulombCollisions(
    name="coul_ss", species=[sees, sees]
)
coul_ee = picmi.CoulombCollisions(
    name="coul_ee", species=[electrons, electrons]
)
mex = picmi.MCCCollisions(
    name="mex", species=ions, background_density=background_density, background_temperature=T_e, background_mass=m_no,
    scattering_processes = {"elastic": {"cross_section": "../../Collision_Cross_Sections/N2/N2_momentum_exchange.dat"}}
)
cex = picmi.MCCCollisions(
    name="cex", species=ions, background_density=background_density, background_temperature=T_e, background_mass=m_no,
    scattering_processes = {"charge_exchange": {"cross_section": "../../Collision_Cross_Sections/N2/N2_charge_exchange.dat"}}
)
ele_scat = picmi.MCCCollisions(
    name="ele_scat", species=electrons, background_density=background_density, background_temperature=T_e, background_mass=m_no,
    scattering_processes = {"elastic": {"cross_section": "../../Collision_Cross_Sections/N2/N2_electron_scattering_total.dat"}}
)
see_scat = picmi.MCCCollisions(
    name="see_scat", species=sees, background_density=background_density, background_temperature=T_e, background_mass=m_no,
    scattering_processes = {"elastic": {"cross_section": "../../Collision_Cross_Sections/N2/N2_electron_scattering_total.dat"}}
)
dr = picmi.DSMCCollisions(
    name = "dr", species=[ions, electrons], product_species=[neut, neut],
    scattering_processes={'two_product_reaction': {"cross_section": "../../Collision_Cross_Sections/N2/N2_ion_electron_diss_recombination.dat", "energy": -4.0}}
)
dr2 = picmi.DSMCCollisions(
    name = "dr2", species=[ions, sees], product_species=[neut, neut],
    scattering_processes={'two_product_reaction': {"cross_section": "../../Collision_Cross_Sections/N2/N2_ion_electron_diss_recombination.dat", "energy": -4.0}}
)


warpx_collisions=[] # Collsions array

# 5 - Coloumb Collisions
warpx_collisions.extend([coul_ie, coul_is, coul_se, coul_ii, coul_ss, coul_ee])

# 6 - Dissacociation Collisions
warpx_collisions.extend([dr, dr2])

# 7 - Ion-Neut MEX Collisions
warpx_collisions.extend([mex])

# 8 - Ion-Neut CEX Collisions
warpx_collisions.extend([cex])

# 9 - Elec-Neut Collisions
warpx_collisions.extend([ele_scat, see_scat])


##########################
# diagnostics
##########################

field_diag = picmi.FieldDiagnostic(
    name="diag1",
    grid=grid,
    period=diagnostic_interval,
    data_list=["Ez", "Jz", "phi", "rho", "rho_electrons", "rho_ions", "rho_sees"],
)

part_diag = picmi.ParticleDiagnostic(
    name="diag1",
    period=diagnostic_interval,
)

scrape_diag = picmi.ParticleBoundaryScrapingDiagnostic(
    name="diag2",
    period=diagnostic_interval,
)

field_diag_av = picmi.TimeAveragedFieldDiagnostic(
    name="diag3",
    grid=grid,
    period=diag_ave_interval,
    warpx_time_average_mode = 'dynamic_start',
    warpx_average_period_steps = diag_ave_interval - 1.0,
    data_list=["Ez", "Jz", "phi", "rho", "rho_electrons", "rho_ions", "rho_sees"],
)


##########################
# simulation setup
##########################

sim = picmi.Simulation(
    solver=solver,
    time_step_size=dt,
    max_steps=t_steps,
    verbose=1,
    warpx_collisions=warpx_collisions,
)

if restart_from is not None:
    sim.amr_restart = restart_from


sim.add_species(
    ions,
    layout=[picmi.PseudoRandomLayout(n_macroparticles_per_cell=[num_particles_per_cell], grid=grid), picmi.PseudoRandomLayout(n_macroparticles_per_cell=[flux_i*dt/particle_weight], grid=grid)],
)
sim.add_species(
    sees,
    layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=[flux_ee*dt/particle_weight_see], grid=grid),
)
sim.add_species(
    electrons,
    layout=[picmi.PseudoRandomLayout(n_macroparticles_per_cell=[num_particles_per_cell], grid=grid), picmi.PseudoRandomLayout(n_macroparticles_per_cell=[flux_e*dt/particle_weight], grid=grid)],
)
sim.add_species(
    neut,
    layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=[50], grid=grid),
)
sim.add_diagnostic(field_diag)
sim.add_diagnostic(part_diag)
sim.add_diagnostic(field_diag_av)
sim.add_diagnostic(scrape_diag)

# Add checkpoints every averaged diagnostic
checkpoint = picmi.Checkpoint(name="chk", period=diag_ave_interval)
sim.add_diagnostic(checkpoint)

sim.initialize_inputs()
sim.initialize_warpx()

##########################
# simulation run
##########################

sim.write_input_file('input_save')
sim.step(t_steps)  # the whole process is done "max_steps" times


