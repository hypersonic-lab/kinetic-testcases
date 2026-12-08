% "The cross-section file must have exactly 2 columns of data, the first
% containing energies in eV and the second the corresponding cross-section
% in . The energy column should represent the kinetic energy of the
% center-of-mass frame. The energy values in this column must be in
% strictly increasing order."
% [WarpXDoc](https://warpx.readthedocs.io/en/latest/usage/parameters.html#collision_name-.-scattering_process-_cross_section)

max_eV = 15;

figure

% data is [ev] x 1E-16 [cm^2] = 1E-20[m^2]
raw_data = readmatrix("N_N2_MEX_raw.csv");
npoints = size(raw_data,1);

scaled_data = raw_data;
scaled_data(:,2) = scaled_data(:,2);

out_data = zeros(npoints*2,2);

out_data(:,1) = linspace(scaled_data(1,1),min(scaled_data(end,1),max_eV),npoints*2);
out_data(:,2) = interp1(scaled_data(:,1),scaled_data(:,2),out_data(:,1));

writematrix(out_data,'Nion_N2_momentum_exchange.dat','Delimiter',' ')
semilogy(out_data(:,1),out_data(:,2),'DisplayName','N-N2 MEX')

