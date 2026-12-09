function cfg = sample_fresh(index)
%SAMPLE_FRESH Fresh independent N=200 test cohort (seed base 970400),
% strictly disjoint from all historical cohorts (930xxx/941xxx/951xxx/961xxx)
% and from all training/validation splits (930100/930200).
% Identical perturbation distributions and 4-class operating condition protocol.

seed_base = 970400;
stream = RandStream('mt19937ar', 'Seed', seed_base + index);
cfg = coord.case_config('C02');
cfg.version = 'synthetic_pitch_v1_fresh_v2';
cfg.numerics.Tend = 6;
cfg.scenario.name = sprintf('fresh_%03d', index);

nom = pitch.parameters();
p = nom.plant;
widths = struct('J',0.2,'k',0.25,'c',0.2,'b',0.3,'Rs',0.1,'Ld',0.05,'Lq',0.05,'psi',0.03);
for key = {'J','k','c','b','Rs','Ld','Lq','psi'}
    p.(key{1}) = p.(key{1}) .* (1 + widths.(key{1}) * (2*rand(stream, 1, 3) - 1));
end
p.Jbeta = p.Jbeta * (1 + 0.15 * (2*rand(stream) - 1));
p.bbeta = p.bbeta * (1 + 0.20 * (2*rand(stream) - 1));
p.Udc   = p.Udc   * (1 + 0.05 * (2*rand(stream) - 1));
cfg.plant = p;

s = cfg.scenario;
s.reference_start = 0.2;
s.reference_duration = 2 + rand(stream) * 0.6;
s.reference_amplitude = (2 + rand(stream)) * pi / 180;
cls = mod(index - 1, 4) + 1;
load_amp = 60000 + 40000 * rand(stream);
s.load_schedule = [0 0; 1.5 load_amp; 4.3 18000];
s.capacity_schedule = [0 80 80 80];
s.report_delay = 0;
if cls >= 2
    s.capacity_schedule = [0 80 80 80; 2 80 80 80*(0.5 + 0.2*rand(stream))];
end
if cls == 3
    s.load_schedule = [0 0; 1.5 load_amp; 2.7 180000; 3.25 load_amp; 4.3 18000];
end
if cls == 4
    s.report_delay = round((0.005 + 0.02*rand(stream)) * 1e4) / 1e4;
end
cfg.measurement.seed = seed_base * 1000 + index;
cfg.measurement.std = [repmat([1e-4 0.03 0.03 0.03], 1, 3), 1e-6, 5e-5] * (0.5 + rand(stream));
if cls == 1
    cfg.measurement.std = zeros(1, 14);
end
s.events = unique([s.load_schedule(:,1); s.capacity_schedule(:,1); s.capacity_schedule(:,1) + s.report_delay])';
cfg.scenario = s;
cfg.sample = struct('split','fresh_test','index',index,'class',cls,'seed',seed_base + index);
end
