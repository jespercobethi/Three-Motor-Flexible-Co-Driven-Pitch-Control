function [iq, s, d] = step_dynamic_v2(y, ref, reported, P, s, dt)
%STEP_DYNAMIC_V2 Improved Multi-Point Elastic Predictive Control Allocation (MPCA v2)
% with allocation-free closed-form 3-variable KKT QP solver.
% Improvements over v1:
%   1) Removes equal-velocity conflict penalty (wv = 0) that opposed asymmetric derating deformation
%   2) Supports multi-point elastic prediction horizon T_list (Nu=1, strictly 3-var convex QP)
%   3) Precomputes reduced output-propagation matrices (CtAd, CtEd) + closed-form KKT QP solver.

t_full = tic;
Jeq = P.Jbeta + sum(P.J .* P.N.^2);
v = (P.Jbeta * y.beta_dot + sum(P.J .* P.N .* y.omega)) / Jeq;
Ua = P.N .* 1.5 .* P.p .* (P.psi .* y.iq + (P.Ld - P.Lq) .* y.id .* y.iq);
friction = sum(P.b .* P.N .* y.omega) + P.bbeta * y.beta_dot;

if isempty(s)
    Tlist = P.v2_T_list;
    mdls = cell(1, numel(Tlist));
    for m = 1:numel(Tlist)
        Pt = P; Pt.prediction_horizon = Tlist(m);
        md = coord.predictor(Pt);
        md.CtAd = md.Ct * md.Ad;
        md.CtEd = md.Ct * md.Ed;
        mdls{m} = md;
    end
    s = struct('observer',[],'mdls',{mdls},'z1',v,'z2',0, ...
        'previous',zeros(3,1),'authority',1,'beta_g',y.beta,'vg',0);
end

[tauhat, s.observer] = coord.momentum_observer(y, P, s.observer, dt);

innov = v - s.z1;
s.z1 = s.z1 + dt * (s.z2 + (sum(Ua) - friction)/Jeq + 2*P.common_wo*innov);
s.z2 = s.z2 + dt * (P.common_wo^2) * innov;

vg_t = s.authority * max(min(ref.speed + P.governor_gain*(ref.beta - s.beta_g), P.max_pitch_rate), -P.max_pitch_rate);
vg = s.vg + max(min(vg_t - s.vg, P.governor_accel*dt), -P.governor_accel*dt);
s.beta_g = s.beta_g + dt*vg + dt*P.governor_gain*(1 - s.authority)*(y.beta - s.beta_g);
accel = (vg - s.vg) / dt;
s.vg = vg;
vref = max(min(vg + P.position_gain*(s.beta_g - y.beta), P.max_pitch_rate), -P.max_pitch_rate);
request = Jeq * (accel + P.common_wc*(vref - s.z1) - s.z2) + friction;

cap = coord.capacity_bounds(reported, reported, P);
f = coord.feasible_set(request, s.previous, cap, P.slew, dt);
scale = max(1, max(P.N .* P.Kt .* P.Imax));

v_out = y.omega ./ P.N;
q = y.beta + (tauhat - P.c .* (v_out - y.beta_dot)) ./ P.k;
x0 = [q'; y.beta; v_out'; y.beta_dot; Ua'];
Mhat = -Jeq * s.z2;

D = eye(3) - f.rho * ones(1, 3);
ws = P.share_weight; wd = P.move_weight; wt = P.torque_weight;
H = (ws + wd) * eye(3);
g = -ws * f.rho * f.total / scale - wd * s.previous(:) / scale;

mdls = s.mdls;
wts  = P.v2_W_list;
for m = 1:numel(mdls)
    md = mdls{m};
    wm = wts(m);
    at = md.CtAd * x0 + md.CtEd * Mhat;
    Tm = D * md.Bt;
    am = D * at / scale;
    H = H + (wm * wt) * (Tm' * Tm);
    g = g + (wm * wt) * (Tm' * am);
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
sol_sec = toc(t_sol);
U = pu * scale;

short = abs(request - f.total);
alpha = max(0, 1 - short / max(abs(request), 100));
s.authority = s.authority + dt / P.governor_recovery * (alpha - s.authority);
s.previous = U;
iq = U' ./ (P.N .* P.Kt);
full_sec = toc(t_full);

md_last = mdls{end};
at_last = md_last.CtAd * x0 + md_last.CtEd * Mhat;
d = struct('U_requested',U','estimated_branch_torque',tauhat,'vref',vref, ...
    'request',request,'feasible',f.total,'rho',f.rho', ...
    'shortfall',request-f.total,'fallback',fallback,'failure',failure, ...
    'slew_relaxed',f.slew_relaxed','tau_prediction',(at_last + md_last.Bt*U)', ...
    'sum_residual',solver.sum_residual*scale,'bound_violation',solver.bound_violation*scale, ...
    'solve_seconds',sol_sec,'full_step_seconds',full_sec, ...
    'beta_governed',s.beta_g,'authority',s.authority,'disturbance_accel',s.z2);
end
