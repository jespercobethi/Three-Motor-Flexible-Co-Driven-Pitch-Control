function run_step5_fresh_n200_worker(worker_id, num_workers)
%RUN_STEP5_FRESH_N200_WORKER Parallel shard runner for ALL 10 methods on the FRESH
% independent N=200 test cohort (seed base 970400, strictly unseen during any tuning).
% All 10 methods share identical 14-state plant, parameters, events, noise, and 800 rad/s SVPWM loop.

root = 'E:/Three_motors_journal_recovery_20261124/restored_project';
addpath(fullfile(root, 'source'));
addpath(fullfile(root, 'revision_20261126'));

spec_file = fullfile(root, 'revision_20261126', 'step5_fresh_n200', 'frozen_protocol_v2.mat');
assert(isfile(spec_file), 'Missing frozen_protocol_v2.mat');
S_spec = load(spec_file, 'proto');
proto = S_spec.proto;

outdir = fullfile(root, 'revision_20261126', 'step5_fresh_n200', 'shards');
if ~isfolder(outdir), mkdir(outdir); end

cfg0 = pitch.parameters('train_ramp');
P_raw = cfg0.controller;
P_base = coord.defaults(P_raw);
P_base.common_wc = 24; P_base.common_wo = 60; P_base.position_gain = 3.2;

% 1-3: Classical projected baselines (exact frozen manuscript gains)
P_ms = P_raw; P_ms.wc = 24; P_ms.position_gain = 3.2; P_ms.capacity_projection = true;
P_dc = P_raw; P_dc.adrc_wc = 28; P_dc.adrc_wo = 70; P_dc.position_gain = 3.2; P_dc.capacity_projection = true;
P_eq = P_raw; P_eq.wc = 12; P_eq.position_gain = 3.2; P_eq.capacity_projection = true;

% 4: Same-outer-loop static allocation (WLS-CA)
P_sta = P_base; P_sta.ext_mode = 'static_analytic';

% 5-8: 4 External recent literature baselines (all tuned to verified interior optima)
P_he = P_base; P_he.ext_mode = 'he2024_adrc_cc'; P_he.he_kc = proto.he_kc;
P_jing = P_base; P_jing.ext_mode = 'jing2023_dca';
P_jing.dca_alpha = proto.jing_alpha; P_jing.dca_vdot_ref = proto.jing_vdot_ref; P_jing.dca_wd_base = 0.05;
P_ma = P_base; P_ma.ext_mode = 'ma2025_hkelm';
P_ma.hkelm_model = proto.hkelm_model; P_ma.ma_wT = proto.ma_wT; P_ma.ma_ww = proto.ma_ww;
P_ma.ma_wdu = proto.ma_wdu; P_ma.ma_solver = 'deterministic';
P_kah = P_base; P_kah.ext_mode = 'kahsay2026_ido';
P_kah.ido_bandwidth = proto.kah_w_ido; P_kah.ido_kd = proto.kah_kd; P_kah.ido_kp = 0;

% 9: Historical Dynamic v1 (Tp=30ms, wt=8, wv=0.05, wd=0.05) for transparent upgrade comparison
P_v1 = P_base; P_v1.ext_mode = 'dynamic_analytic';

% 10: Proposed Dynamic v2 (wv=0, lam=120, Tp=15ms + closed-form KKT QP)
P_v2 = P_base; P_v2.ext_mode = 'dynamic_v2_mpca';
P_v2.observer_bandwidth = proto.v2_lambda;
P_v2.v2_T_list = proto.v2_T_list; P_v2.v2_W_list = proto.v2_W_list;
P_v2.torque_weight = proto.v2_wt; P_v2.velocity_weight = 0.0; P_v2.move_weight = proto.v2_wd;

methods = {
    'master_torque_pi',       'master_torque_pi',  P_ms;
    'legacy_v2_adapted',      'legacy_v2_adapted', P_dc;
    'equal_torque_pi',        'equal_torque_pi',   P_eq;
    'static_capacity_ladrc',  'coordinated_qp',    P_sta;
    'he2024_adrc_cc',         'coordinated_qp',    P_he;
    'jing2023_dca',           'coordinated_qp',    P_jing;
    'ma2025_hkelm',           'coordinated_qp',    P_ma;
    'kahsay2026_ido',         'coordinated_qp',    P_kah;
    'dynamic_v1_orig',        'coordinated_qp',    P_v1;
    'dynamic_v2_mpca',        'coordinated_qp',    P_v2;
};

sample_list = worker_id:num_workers:200;
fprintf('Fresh N200 Worker %d/%d starting (%d samples x 10 methods = %d runs)\n', ...
    worker_id, num_workers, numel(sample_list), numel(sample_list)*10);

rows = [];
obs_rows = [];
for idx = 1:numel(sample_list)
    s = sample_list(idx);
    cfg_tpl = rev.sample_fresh(s);
    cls = cfg_tpl.sample.class;
    for m = 1:size(methods, 1)
        mid = methods{m, 1};
        mth = methods{m, 2};
        Pm  = methods{m, 3};
        cfg = cfg_tpl;
        cfg.controller = Pm;
        cfg.method = mth;
        cfg.method_id = mid;

        r = rev.simulate_ext(cfg);
        rw = study.evaluate(r);
        rw.sample_index = s;
        rw.class = cls;
        rows = [rows; rw]; %#ok<AGROW>

        % Record observer total/common/diff RMS for momentum-diff (v2) vs IDO (Kahsay2026)
        if strcmp(mid, 'dynamic_v2_mpca') || strcmp(mid, 'kahsay2026_ido')
            every = round(cfg.numerics.motion_period / cfg.numerics.Ts);
            ix = 1:every:(numel(r.t) - 1);
            tau_act = r.tau(ix, :);
            tau_hat = vertcat(r.motion.estimated_branch_torque);
            rho_k   = vertcat(r.motion.rho);
            e = tau_hat - tau_act;
            e_par = rho_k .* sum(e, 2);
            e_dif = e - e_par;
            obs_rows = [obs_rows; struct('sample',s,'case_id',string(cfg.scenario.name), ...
                'class',cls,'method_id',string(mid), ...
                'obs_total_rms_Nm',sqrt(mean(e(:).^2)), ...
                'obs_common_rms_Nm',sqrt(mean(e_par(:).^2)), ...
                'obs_diff_rms_Nm',sqrt(mean(e_dif(:).^2)))]; %#ok<AGROW>
        end
    end
    if mod(idx, 5) == 0 || idx == numel(sample_list)
        fprintf('  Worker %d: %d/%d samples done\n', worker_id, idx, numel(sample_list));
    end
end

T_rows = struct2table(rows);
T_obs  = struct2table(obs_rows);
writetable(T_rows, fullfile(outdir, sprintf('shard_%02d_metrics.csv', worker_id)));
writetable(T_obs,  fullfile(outdir, sprintf('shard_%02d_obs.csv', worker_id)));
save(fullfile(outdir, sprintf('shard_%02d.mat', worker_id)), 'T_rows', 'T_obs', '-v7');
fprintf('Fresh N200 Worker %d/%d DONE.\n', worker_id, num_workers);
end
