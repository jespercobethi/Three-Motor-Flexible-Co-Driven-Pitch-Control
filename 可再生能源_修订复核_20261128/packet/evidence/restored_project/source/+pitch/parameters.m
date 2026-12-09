function cfg=parameters(scenario)
% Explicit hypothetical research object. No claim of a specific turbine.
if nargin<1, scenario='train_ramp'; end
n=3; p.n=n; p.p=3;
p.Rs=0.0313903*ones(1,n);
p.Ld=1.29424/(2*pi*58)*ones(1,n);
p.Lq=1.35672/(2*pi*58)*ones(1,n);
p.psi=136.189*sqrt(2/3)/(2*pi*58)*ones(1,n);
p.J=.06*ones(1,n); p.b=.002*ones(1,n);
p.N=600*ones(1,n); p.k=2e7*ones(1,n); p.c=2e5*ones(1,n);
p.Jbeta=1e5; p.bbeta=3000; p.Udc=200; p.Imax=80*ones(1,n);
cfg.version='synthetic_pitch_v1'; cfg.plant=p;
ctrl=p; ctrl.Kt=1.5*p.p*p.psi;
ctrl.Kp_i=(p.Ld+p.Lq)/2*800; ctrl.Ki_i=p.Rs*800; ctrl.Kaw_i=800;
ctrl.position_gain=1.6; ctrl.max_pitch_rate=3*pi/180;
ctrl.wc=3; ctrl.adrc_wc=8.25; ctrl.adrc_wo=18;
ctrl.balance_kp=.15; ctrl.balance_ki=.6;
cfg.controller=ctrl; cfg.method='equal_torque_pi';
cfg.numerics=struct('Ts',1e-4,'motion_period',1e-3,'substeps',1,'Tend',4);
cfg.scenario=struct('name',scenario,'reference_amplitude',3*pi/180,...
    'reference_start',.3,'reference_duration',2.5,'load_time',1.6,...
    'load_amplitude',12000,'events',[.3 1.6 2.8]);
if strcmp(scenario,'validation_mismatch')
    cfg.plant.J=p.J.*[.8 .9 1.1]; cfg.plant.k=p.k.*[.8 1.15 1.05];
    cfg.plant.c=p.c.*[.9 1.1 1]; cfg.plant.b=p.b.*[1.2 .8 1];
    cfg.plant.Rs=p.Rs.*[1.08 .94 1.02];
    cfg.scenario.load_amplitude=18000; cfg.scenario.load_time=1.8;
    cfg.scenario.events=[.3 1.8 2.8];
elseif ~strcmp(scenario,'train_ramp')
    error('pitch:scenario','Unknown scenario');
end
cfg.measurement=struct('type','ideal_encoders_and_dq_currents','noise',0);
end
