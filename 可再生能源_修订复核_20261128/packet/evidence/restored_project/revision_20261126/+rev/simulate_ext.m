function res = simulate_ext(cfg)
%SIMULATE_EXT Exact mirror of pitch.simulate using identical 14-state RK4 plant,
% 800 rad/s SVPWM current controller, measurement noise stream, and scenario events,
% dispatching extended external baselines without touching frozen source/+pitch/.

pitch.validate_config(cfg);
p = cfg.plant; P = cfg.controller; n = p.n;
dt = cfg.numerics.Ts; count = round(cfg.numerics.Tend/dt); every = round(cfg.numerics.motion_period/dt);
t = (0:count)' * dt; X = zeros(count+1, 4*n+2); Ud = zeros(count, n); Uq = Ud; iqref = Ud;
tau = zeros(count+1, n); Te = tau; E = zeros(count+1, 1); balance = zeros(count, 3);
refrec = zeros(count+1, 1); sat = false(count, n); x = zeros(4*n+2, 1);
if isfield(cfg, 'initial_state'), x = cfg.initial_state; end
s = []; si = []; iq = zeros(1, n);
extended = isfield(cfg, 'extended') && cfg.extended;
if extended
    captrue = zeros(count+1, n); capreport = captrue; requested = zeros(count, n);
    rawUd = requested; rawUq = requested; loadrec = zeros(count+1, 1);
    motion = cell(1, ceil(count/every)); mi = 0; Y = X;
    stream = RandStream('mt19937ar', 'Seed', cfg.measurement.seed);
    noise = randn(stream, count+1, 14) .* cfg.measurement.std;
end

for k = 1:count+1
    assert(all(isfinite(x)), 'pitch:nonfinite', 'Nonfinite state at sample %d', k);
    X(k,:) = x'; r = pitch.reference(t(k), cfg.scenario); refrec(k) = r.beta;
    M = cfg.scenario.load_amplitude * (t(k) >= cfg.scenario.load_time);
    if extended
        [p, M, ct, cr] = pitch.scenario_at(t(k), cfg);
        captrue(k,:) = ct; capreport(k,:) = cr; loadrec(k) = M;
        Y(k,:) = x' + noise(k,:);
    end
    [~, d] = pitch.plant_rhs(t(k), x, zeros(2, n), p, M); tau(k,:) = d.tau; Te(k,:) = d.Te;
    E(k) = pitch.energy(x, p);
    if k == count+1, break; end
    y = pitch.measurements(x, n);
    if extended, y = pitch.measurements(Y(k,:)', n); end
    if mod(k-1, every) == 0
        if strcmp(cfg.method, 'coordinated_qp') && isfield(P, 'ext_mode')
            if strcmp(P.ext_mode, 'he2024_adrc_cc')
                t_f = tic;
                [iq, s, di] = rev.step_he2024_adrc_cc(y, r, cr, P, s, cfg.numerics.motion_period);
                di.full_step_seconds = toc(t_f);
            elseif strcmp(P.ext_mode, 'dynamic_v2_mpca')
                [iq, s, di] = rev.step_dynamic_v2(y, r, cr, P, s, cfg.numerics.motion_period);
            else
                [iq, s, di] = rev.controller_step_ext(y, r, cr, P, s, cfg.numerics.motion_period);
            end
        elseif strcmp(cfg.method, 'coordinated_qp')
            % Fallback to frozen original controller
            t_f = tic;
            [iq, s, di] = pitch.controller_step(y, r, cr, P, s, cfg.numerics.motion_period);
            di.full_step_seconds = toc(t_f);
        else
            % Classical projected baselines (master_torque_pi, legacy_v2_adapted, equal_torque_pi)
            t_f = tic;
            [iq, s, di] = baselines.projected_step(cfg.method, y, r, cr, P, s, cfg.numerics.motion_period);
            di.full_step_seconds = toc(t_f);
        end
        if extended, mi = mi + 1; di.t = t(k); motion{mi} = di; end
    end
    applied = iq;
    if extended, requested(k,:) = iq; applied = max(min(iq, ct), -ct); end
    [u, si, ci] = pitch.current_controller(y, applied, P, si, dt);
    if extended && p.Udc ~= P.Udc
        before = u; factor = min(1, (p.Udc/sqrt(3)) ./ max(hypot(u(1,:), u(2,:)), eps)); u = u .* factor;
        si.integral = si.integral + dt * P.Kaw_i * (u - before);
        ci.saturated = ci.saturated | factor < 1 - 1e-12;
    end
    if extended, rawUd(k,:) = ci.raw(1,:); rawUq(k,:) = ci.raw(2,:); end
    Ud(k,:) = u(1,:); Uq(k,:) = u(2,:); iqref(k,:) = applied; sat(k,:) = ci.saturated;
    [~, power] = pitch.plant_rhs(t(k), x, u, p, M);
    balance(k,:) = [power.electrical_power power.loss power.load_power];
    h = dt / cfg.numerics.substeps;
    for j = 1:cfg.numerics.substeps
        tk = t(k) + (j-1)*h;
        k1 = pitch.plant_rhs(tk, x, u, p, M);
        k2 = pitch.plant_rhs(tk+h/2, x+h*k1/2, u, p, M);
        k3 = pitch.plant_rhs(tk+h/2, x+h*k2/2, u, p, M);
        k4 = pitch.plant_rhs(tk+h, x+h*k3, u, p, M);
        x = x + h/6*(k1 + 2*k2 + 2*k3 + k4);
    end
end

res = struct('t',t,'x',X,'beta',X(:,end-1),'beta_dot',X(:,end),'beta_ref',refrec, ...
    'tau',tau,'Te',Te,'Ud',Ud,'Uq',Uq,'iq_ref',iqref,'voltage_saturated',sat, ...
    'energy',E,'sampled_power',[balance;nan(1,3)],'cfg',cfg, ...
    'signal_timing','states/tau at t; input held on following interval, final state has no input');
if extended
    res.capacity_true = captrue; res.capacity_reported = capreport;
    res.iq_ref_requested = requested; res.ud_cmd = rawUd; res.uq_cmd = rawUq;
    res.measurements = Y; res.motion = [motion{:}]; res.load = loadrec;
    res.event_log = cfg.scenario;
end
end
