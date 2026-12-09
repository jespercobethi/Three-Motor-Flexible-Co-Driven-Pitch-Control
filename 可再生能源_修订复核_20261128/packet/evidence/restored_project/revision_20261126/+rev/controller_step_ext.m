function [iq, s, d] = controller_step_ext(y, ref, reported, P, s, dt)
%CONTROLLER_STEP_EXT Extended same-outer-loop controller supporting:
%   - 'dynamic_analytic'   : exact closed-form KKT QP (mathematically identical to dynamic_capacity_ladrc)
%   - 'static_analytic'    : exact closed-form KKT QP without prediction
%   - 'kahsay2026_ido'     : Kahsay et al. (Energies 2026) IDO + torsional-torque-derivative damping
%   - 'jing2023_dca'       : Jing et al. (CCC 2023) rate-dependent dynamic weighted QP allocation
%   - 'ma2025_hkelm'       : Ma et al. (JEMI 2025) CGSSA-HKELM data-driven MPC + feedback correction
% Measures BOTH full_step_seconds (entire 1 ms control task) and solve_seconds (allocator solver).

t_full = tic;
Jeq = P.Jbeta + sum(P.J .* P.N.^2);
v = (P.Jbeta * y.beta_dot + sum(P.J .* P.N .* y.omega)) / Jeq;
Ua = P.N .* 1.5 .* P.p .* (P.psi .* y.iq + (P.Ld - P.Lq) .* y.id .* y.iq);
friction = sum(P.b .* P.N .* y.omega) + P.bbeta * y.beta_dot;

if isempty(s)
    mdl = coord.predictor(P);
    mdl.CtAd = mdl.Ct * mdl.Ad;
    mdl.CtEd = mdl.Ct * mdl.Ed;
    mdl.CvAd = mdl.Cv * mdl.Ad;
    mdl.CvEd = mdl.Cv * mdl.Ed;
    s = struct('observer',[],'model',mdl,'z1',v,'z2',0, ...
        'previous',zeros(3,1),'authority',1,'beta_g',y.beta,'vg',0,'ext_state',[]);
end

[tauhat, s.observer] = coord.momentum_observer(y, P, s.observer, dt);

% Outer ESO & reference governor (identical across all same-outer-loop comparators)
innovation = v - s.z1;
s.z1 = s.z1 + dt * (s.z2 + (sum(Ua) - friction)/Jeq + 2*P.common_wo*innovation);
s.z2 = s.z2 + dt * (P.common_wo^2) * innovation;
authority = s.authority;
if ~P.use_antiwindup, authority = 1; end
vg_target = authority * max(min(ref.speed + P.governor_gain*(ref.beta - s.beta_g), P.max_pitch_rate), -P.max_pitch_rate);
vg = s.vg + max(min(vg_target - s.vg, P.governor_accel*dt), -P.governor_accel*dt);
s.beta_g = s.beta_g + dt*vg;
if P.use_antiwindup, s.beta_g = s.beta_g + dt*P.governor_gain*(1-authority)*(y.beta - s.beta_g); end
accel = (vg - s.vg)/dt;
s.vg = vg;
vref = max(min(vg + P.position_gain*(s.beta_g - y.beta), P.max_pitch_rate), -P.max_pitch_rate);
request = Jeq * (accel + P.common_wc*(vref - s.z1) - s.z2) + friction;

ip = reported;
if ~P.use_capacity, ip = P.Imax; end
cap = coord.capacity_bounds(ip, ip, P);

mode = P.ext_mode;
obs_report = tauhat;
switch mode
    case {'dynamic_analytic', 'static_analytic'}
        use_pred = strcmp(mode, 'dynamic_analytic');
        f = coord.feasible_set(request, s.previous, cap, P.slew, dt);
        scale = max(1, max(P.N .* P.Kt .* P.Imax));
        ws = P.share_weight; wd = P.move_weight * P.use_movement;
        H = (ws + wd) * eye(3);
        g = -ws * f.rho * f.total / scale - wd * s.previous(:) / scale;
        if use_pred
            v_out = y.omega ./ P.N;
            q = y.beta + (tauhat - P.c .* (v_out - y.beta_dot)) ./ P.k;
            x0 = [q'; y.beta; v_out'; y.beta_dot; Ua'];
            Mhat = -Jeq * s.z2;
            at = s.model.CtAd * x0 + s.model.CtEd * Mhat;
            av = s.model.CvAd * x0 + s.model.CvEd * Mhat;
            D = eye(3) - f.rho * ones(1,3);
            V = eye(3) - ones(3)/3;
            T_mat = D * s.model.Bt;
            a_vec = D * at / scale;
            Q_mat = V * s.model.Bv * scale / P.velocity_scale;
            b_vec = V * av / P.velocity_scale;
            H = H + P.torque_weight*(T_mat'*T_mat) + P.velocity_weight*(Q_mat'*Q_mat);
            g = g + P.torque_weight*(T_mat'*a_vec) + P.velocity_weight*(Q_mat'*b_vec);
            tau_pred_base = at;
        else
            tau_pred_base = zeros(3,1);
        end
        H = 0.5 * (H + H');
        t_sol = tic;
        fallback = false; failure = '';
        try
            [pu, solver] = rev.solve_box_qp_analytic(H, g, f.lower/scale, f.upper/scale, f.total/scale);
        catch ME
            fallback = true; failure = [ME.identifier ': ' ME.message];
            pu = coord.project_box_sum(f.rho*f.total/scale, f.lower/scale, f.upper/scale, f.total/scale);
            solver = struct('status','fallback','objective',NaN,'active',[], ...
                'sum_residual',abs(sum(pu)-f.total/scale), ...
                'bound_violation',max([0; f.lower/scale-pu; pu-f.upper/scale]));
        end
        solve_sec = toc(t_sol);
        U = pu * scale;
        alloc = struct('feasible',f,'solver',solver,'fallback',fallback,'failure',failure, ...
            'solve_seconds',solve_sec,'scale',scale,'tau_prediction',tau_pred_base + s.model.Bt*U);
    case 'kahsay2026_ido'
        [U, s.ext_state, alloc] = rev.allocate_kahsay2026_ido(request, s.previous, cap, P, dt, y, s.ext_state);
        obs_report = alloc.ido_tau_hat; % report IDO shaft-torque estimate for observer comparison!
    case 'jing2023_dca'
        [U, s.ext_state, alloc] = rev.allocate_jing2023_dca(request, s.previous, cap, P, dt, s.ext_state);
    case 'ma2025_hkelm'
        [U, s.ext_state, alloc] = rev.allocate_ma2025_hkelm(request, s.previous, cap, P, dt, y, vref, s.ext_state);
    otherwise
        error('rev:mode', 'Unknown ext_mode: %s', mode);
end

short = abs(request - alloc.feasible.total);
alpha = max(0, 1 - short / max(abs(request), 100));
s.authority = s.authority + dt / P.governor_recovery * (alpha - s.authority);
s.previous = U;
iq = U' ./ (P.N .* P.Kt);
full_sec = toc(t_full);

d = struct('U_requested',U','estimated_branch_torque',obs_report,'vref',vref, ...
    'request',request,'feasible',alloc.feasible.total,'rho',alloc.feasible.rho', ...
    'shortfall',request-alloc.feasible.total,'fallback',alloc.fallback,'failure',alloc.failure, ...
    'slew_relaxed',alloc.feasible.slew_relaxed','tau_prediction',alloc.tau_prediction', ...
    'sum_residual',alloc.solver.sum_residual*alloc.scale, ...
    'bound_violation',alloc.solver.bound_violation*alloc.scale, ...
    'solve_seconds',alloc.solve_seconds,'full_step_seconds',full_sec, ...
    'beta_governed',s.beta_g,'authority',s.authority,'disturbance_accel',s.z2);
end
