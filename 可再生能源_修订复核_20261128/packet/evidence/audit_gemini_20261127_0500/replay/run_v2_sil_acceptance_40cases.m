function out = run_v2_sil_acceptance_40cases()
%RUN_V2_SIL_ACCEPTANCE_40CASES Independent working-copy 40-case (fresh_001..040,
% 240,000 control steps) C-SIL acceptance test against the PRODUCTION Dynamic v2
% MATLAB entry (+rev/step_dynamic_v2.m) that generated the paper's main N=200 table.
%
% Also evaluates:
%   1) Per-case & batch comparison of archived controller_sil.exe vs aligned controller_sil_v2_aligned.exe
%      on identical production inputs (threshold: 1e-6 N.m per step)
%   2) Clean single-thread desktop QPC timing (separate from numerical verification)
%   3) Same-cohort (fresh_001..040) single-factor check of:
%      (a) Governor update order closed-loop impact (step-start vs sequential on Dynamic v2)
%      (b) Observer bandwidth lambda=60 vs lambda=120 on the exact same cohort & controller

root = 'E:/Three_motors_journal_recovery_20261124/restored_project';
revdir = fullfile(root, 'revision_20261126');
outdir = fileparts(mfilename('fullpath'));
addpath(fullfile(root, 'source'));
addpath(revdir);

maxNumCompThreads(1);

archived_exe = fullfile(revdir, 'c_sil', 'controller_sil.exe');
aligned_exe  = fullfile(outdir, 'controller_sil_v2_aligned.exe');
param_bin    = fullfile(revdir, 'step4_sil_timing', 'params_dynamic_v2.bin');
assert(isfile(archived_exe), 'Missing archived C binary: %s', archived_exe);
assert(isfile(aligned_exe),  'Missing aligned C binary: %s', aligned_exe);
assert(isfile(param_bin),    'Missing params_dynamic_v2.bin: %s', param_bin);

% Load frozen protocol v2 parameters
S_p = load(fullfile(revdir, 'step5_fresh_n200', 'frozen_protocol_v2.mat'), 'proto');
proto = S_p.proto;

cfg0 = pitch.parameters('train_ramp');
P_base = coord.defaults(cfg0.controller);
P_base.common_wc = 24; P_base.common_wo = 60; P_base.position_gain = 3.2;

P_v2 = P_base;
P_v2.observer_bandwidth = proto.v2_lambda;
P_v2.prediction_horizon = proto.v2_T_list(1);
P_v2.torque_weight      = proto.v2_wt;
P_v2.velocity_weight    = 0.0;
P_v2.move_weight        = proto.v2_wd;
P_v2.ext_mode           = 'dynamic_v2_mpca';
P_v2.v2_T_list          = proto.v2_T_list;
P_v2.v2_W_list          = proto.v2_W_list;

% Canonical (sequential governor update) with IDENTICAL v2 parameters for closed-loop sensitivity check
P_v2_seq = rmfield(P_v2, {'ext_mode', 'v2_T_list', 'v2_W_list'});

% Same-cohort single-factor observer bandwidth ablation: lambda=60 with identical v2 allocator
P_v2_lam60 = P_v2;
P_v2_lam60.observer_bandwidth = 60;

T_saved = readtable(fullfile(revdir, 'step5_fresh_n200', 'fresh_n200_all_10methods_metrics.csv'), 'TextType', 'string');
cls_names = ["Normal", "Derating", "HeavyLoad", "Delay"];

n_cases = 40;
n_steps = 6000;
total_steps = n_cases * n_steps;
in_all     = zeros(19, total_steps);
ref_U_all  = zeros(3, total_steps);
ref_iq_all = zeros(3, total_steps);

case_meta = repmat(struct('sample',0,'case_id',"",'class',"", ...
    'share_v2_Nm',0,'share_saved_diff_Nm',0,'share_seq_Nm',0,'angle_v2_deg',0,'angle_seq_deg',0, ...
    'obs_tot_lam120',0,'obs_com_lam120',0,'obs_dif_lam120',0, ...
    'obs_tot_lam60',0,'obs_com_lam60',0,'obs_dif_lam60',0,'share_lam60_Nm',0), n_cases, 1);

fprintf('=== Running 40 production Dynamic v2 trajectories (fresh_001..040) ===\n');
for s = 1:n_cases
    cfg = rev.sample_fresh(s);
    cfg.method = 'coordinated_qp';
    cfg.method_id = 'dynamic_v2_mpca';
    cfg.controller = P_v2;
    r = rev.simulate_ext(cfg);
    m_v2 = study.evaluate(r);

    row_s = T_saved(T_saved.sample_index == s & T_saved.method_id == "dynamic_v2_mpca", :);
    assert(height(row_s) == 1);

    every = round(cfg.numerics.motion_period / cfg.numerics.Ts);
    ix = 1:every:(numel(r.t) - 1);
    assert(numel(ix) == n_steps);
    t_ctrl = r.t(ix);
    ref_b = zeros(n_steps, 1); ref_v = zeros(n_steps, 1);
    for k = 1:n_steps
        rr = pitch.reference(t_ctrl(k), cfg.scenario);
        ref_b(k) = rr.beta; ref_v(k) = rr.speed;
    end
    col_ix = ((s - 1) * n_steps + 1):(s * n_steps);
    in_all(:, col_ix)     = [r.measurements(ix, :), ref_b, ref_v, r.capacity_reported(ix, :)]';
    U_step5               = vertcat(r.motion.U_requested)';
    ref_U_all(:, col_ix)  = U_step5;
    ref_iq_all(:, col_ix) = U_step5 ./ (P_v2.N(:) .* P_v2.Kt(:));

    % Observer decomposition on lam=120
    tau_act = r.tau(ix, :);
    tau_hat = vertcat(r.motion.estimated_branch_torque);
    rho_k   = vertcat(r.motion.rho);
    e120    = tau_hat - tau_act;
    ep120   = rho_k .* sum(e120, 2);
    ed120   = e120 - ep120;

    % Closed-loop check 1: Sequential governor order (pitch.controller_step with identical v2 params)
    cfg_seq = cfg;
    cfg_seq.controller = P_v2_seq;
    r_seq = pitch.simulate(cfg_seq);
    m_seq = study.evaluate(r_seq);

    % Closed-loop check 2: Same-cohort single-factor lambda=60 (identical v2 allocator, Tp=15ms, wv=0)
    cfg_60 = cfg;
    cfg_60.controller = P_v2_lam60;
    r_60 = rev.simulate_ext(cfg_60);
    m_60 = study.evaluate(r_60);
    tau_act60 = r_60.tau(ix, :);
    tau_hat60 = vertcat(r_60.motion.estimated_branch_torque);
    rho_k60   = vertcat(r_60.motion.rho);
    e60       = tau_hat60 - tau_act60;
    ep60      = rho_k60 .* sum(e60, 2);
    ed60      = e60 - ep60;

    case_meta(s).sample              = s;
    case_meta(s).case_id             = string(cfg.scenario.name);
    case_meta(s).class               = cls_names(cfg.sample.class);
    case_meta(s).share_v2_Nm         = m_v2.capacity_share_rms_Nm;
    case_meta(s).share_saved_diff_Nm = m_v2.capacity_share_rms_Nm - row_s.capacity_share_rms_Nm;
    case_meta(s).share_seq_Nm        = m_seq.capacity_share_rms_Nm;
    case_meta(s).angle_v2_deg        = m_v2.angle_rmse_deg;
    case_meta(s).angle_seq_deg       = m_seq.angle_rmse_deg;
    case_meta(s).obs_tot_lam120      = sqrt(mean(e120(:).^2));
    case_meta(s).obs_com_lam120      = sqrt(mean(ep120(:).^2));
    case_meta(s).obs_dif_lam120      = sqrt(mean(ed120(:).^2));
    case_meta(s).obs_tot_lam60       = sqrt(mean(e60(:).^2));
    case_meta(s).obs_com_lam60       = sqrt(mean(ep60(:).^2));
    case_meta(s).obs_dif_lam60       = sqrt(mean(ed60(:).^2));
    case_meta(s).share_lam60_Nm      = m_60.capacity_share_rms_Nm;

    if mod(s, 10) == 0
        fprintf('  Completed %d/40 trajectories...\n', s);
    end
end

% Write unified 40-case binary input file in working directory
in_bin       = fullfile(outdir, 'inputs_prod_v2_40cases.bin');
out_arch_bin = fullfile(outdir, 'outputs_archived_c_40cases.bin');
out_algn_bin = fullfile(outdir, 'outputs_aligned_c_40cases.bin');

fi = fopen(in_bin, 'wb'); assert(fi >= 0);
fwrite(fi, int32([n_cases, n_steps]), 'int32');
fwrite(fi, in_all, 'double');
fclose(fi);

% Execute archived C binary (25x batch timing on exact production inputs)
cmd_arch = sprintf('"%s" "%s" "%s" "%s" 25', ...
    strrep(archived_exe,'/','\'), strrep(param_bin,'/','\'), strrep(in_bin,'/','\'), strrep(out_arch_bin,'/','\'));
[rc1, txt_arch] = system(cmd_arch);
assert(rc1 == 0, 'Archived C failed: %s', txt_arch);
fprintf('Archived C: %s\n', strtrim(txt_arch));

% Execute aligned C binary (25x batch timing on exact production inputs)
cmd_algn = sprintf('"%s" "%s" "%s" "%s" 25', ...
    strrep(aligned_exe,'/','\'), strrep(param_bin,'/','\'), strrep(in_bin,'/','\'), strrep(out_algn_bin,'/','\'));
[rc2, txt_algn] = system(cmd_algn);
assert(rc2 == 0, 'Aligned C failed: %s', txt_algn);
fprintf('Aligned  C: %s\n', strtrim(txt_algn));

% Read outputs
fo1 = fopen(out_arch_bin, 'rb'); out_arch = fread(fo1, [6, total_steps], 'double'); fclose(fo1);
fo2 = fopen(out_algn_bin, 'rb'); out_algn = fread(fo2, [6, total_steps], 'double'); fclose(fo2);
assert(size(out_arch, 2) == total_steps && size(out_algn, 2) == total_steps);

% Compute per-case acceptance table (threshold = 1e-6 N.m)
tol_Nm = 1e-6;
rows = repmat(struct('sample',0,'case_id',"",'class',"",'steps',n_steps, ...
    'max_dU_archived_Nm',0,'rms_dU_archived_Nm',0,'max_diq_archived_A',0,'exceed_1e6_archived',0, ...
    'max_dU_aligned_Nm',0,'rms_dU_aligned_Nm',0,'max_diq_aligned_A',0,'exceed_1e6_aligned',0, ...
    'pass_aligned',true), n_cases, 1);

for s = 1:n_cases
    col_ix = ((s - 1) * n_steps + 1):(s * n_steps);
    U_ref  = ref_U_all(:, col_ix);
    iq_ref = ref_iq_all(:, col_ix);

    dU_arch  = out_arch(4:6, col_ix) - U_ref;
    diq_arch = out_arch(1:3, col_ix) - iq_ref;
    dU_algn  = out_algn(4:6, col_ix) - U_ref;
    diq_algn = out_algn(1:3, col_ix) - iq_ref;

    rows(s).sample              = s;
    rows(s).case_id             = case_meta(s).case_id;
    rows(s).class               = case_meta(s).class;
    rows(s).steps               = n_steps;
    rows(s).max_dU_archived_Nm  = max(abs(dU_arch(:)));
    rows(s).rms_dU_archived_Nm  = sqrt(mean(dU_arch(:).^2));
    rows(s).max_diq_archived_A  = max(abs(diq_arch(:)));
    rows(s).exceed_1e6_archived = sum(any(abs(dU_arch) > tol_Nm, 1));
    rows(s).max_dU_aligned_Nm   = max(abs(dU_algn(:)));
    rows(s).rms_dU_aligned_Nm   = sqrt(mean(dU_algn(:).^2));
    rows(s).max_diq_aligned_A   = max(abs(diq_algn(:)));
    rows(s).exceed_1e6_aligned  = sum(any(abs(dU_algn) > tol_Nm, 1));
    rows(s).pass_aligned        = (rows(s).exceed_1e6_aligned == 0);
end

T_per_case = struct2table(rows);
T_meta     = struct2table(case_meta);

% Clean up large temporary binary files (>35 MB) after computing exact metrics
% Independent audit: verify the supplied binary against the locally rebuilt binary on the same inputs.
del_bin=fullfile(root,'revision_v2_final_20261126','c_sil_aligned','controller_sil_v2_aligned.exe');
del_out=fullfile(outdir,'outputs_delivered_audit.bin');
[del_rc,~]=system(sprintf('"%s" "%s" "%s" "%s" 1',del_bin,param_bin,in_bin,del_out));
assert(del_rc==0,'Delivered binary did not run');
fid=fopen(del_out,'rb'); assert(fid>=0); del_values=fread(fid,[6,total_steps],'double'); fclose(fid);
assert(isequal(size(del_values),size(out_algn)) && all(isfinite(del_values(:))));
fprintf('DELIVERED_VS_REBUILT_MAX_ALL_OUTPUTS %.17g\n',max(abs(del_values(:)-out_algn(:))));
assert(isequal(del_values,out_algn),'Supplied and locally rebuilt C outputs differ.');
delete(del_out);
delete(in_bin); delete(out_arch_bin); delete(out_algn_bin);

% Parse C timing from stdout
tok_arch = parse_bench(txt_arch);
tok_algn = parse_bench(txt_algn);

[worst_arch_val, worst_arch_idx] = max(T_per_case.max_dU_archived_Nm);
[worst_algn_val, worst_algn_idx] = max(T_per_case.max_dU_aligned_Nm);

dU_arch_all = out_arch(4:6, :) - ref_U_all;
dU_algn_all = out_algn(4:6, :) - ref_U_all;
diq_arch_all = out_arch(1:3, :) - ref_iq_all;
diq_algn_all = out_algn(1:3, :) - ref_iq_all;

T_summary = table( ...
    ["archived_controller_sil"; "aligned_controller_sil_v2"], ...
    [n_cases; n_cases], [total_steps; total_steps], ...
    [max(abs(dU_arch_all(:))); max(abs(dU_algn_all(:)))], ...
    [sqrt(mean(dU_arch_all(:).^2)); sqrt(mean(dU_algn_all(:).^2))], ...
    [max(abs(diq_arch_all(:))); max(abs(diq_algn_all(:)))], ...
    [sum(T_per_case.exceed_1e6_archived); sum(T_per_case.exceed_1e6_aligned)], ...
    [T_per_case.case_id(worst_arch_idx); T_per_case.case_id(worst_algn_idx)], ...
    [tok_arch.batch_mean_us; tok_algn.batch_mean_us], ...
    [tok_arch.per_step_mean_us; tok_algn.per_step_mean_us], ...
    [tok_arch.p50_us; tok_algn.p50_us], ...
    [tok_arch.p95_us; tok_algn.p95_us], ...
    [tok_arch.p99_us; tok_algn.p99_us], ...
    [tok_arch.p999_us; tok_algn.p999_us], ...
    [tok_arch.max_us; tok_algn.max_us], ...
    [tok_arch.over_1ms; tok_algn.over_1ms], ...
    'VariableNames', {'binary','trajectories','total_steps', ...
    'max_dU_Nm','rms_dU_Nm','max_diq_A','total_exceed_1e6_steps','worst_case_id', ...
    'c_batch_mean_us','c_per_step_mean_us','c_p50_us','c_p95_us','c_p99_us','c_p999_us','c_max_us','c_over_1ms'});

writetable(T_per_case, fullfile(outdir, 'sil_acceptance_40cases_per_case.csv'));
writetable(T_summary,  fullfile(outdir, 'sil_acceptance_40cases_summary.csv'));
writetable(T_meta,     fullfile(outdir, 'same_cohort_sensitivity_40cases.csv'));

fprintf('\n=== 40-CASE SIL ACCEPTANCE SUMMARY ===\n');
disp(T_summary);

fprintf('\n=== CLOSED-LOOP GOVERNOR ORDER SENSITIVITY (fresh_001..040) ===\n');
hl = T_meta.class == "HeavyLoad";
fprintf('All 40 cases: share_v2(step-start)=%.6f Nm, share_seq(sequential)=%.6f Nm, max|diff|=%.6f Nm, mean_diff=%.6f Nm\n', ...
    mean(T_meta.share_v2_Nm), mean(T_meta.share_seq_Nm), max(abs(T_meta.share_v2_Nm - T_meta.share_seq_Nm)), mean(T_meta.share_v2_Nm - T_meta.share_seq_Nm));
fprintf('HeavyLoad 10: share_v2(step-start)=%.6f Nm, share_seq(sequential)=%.6f Nm, max|diff|=%.6f Nm, mean_diff=%.6f Nm\n', ...
    mean(T_meta.share_v2_Nm(hl)), mean(T_meta.share_seq_Nm(hl)), max(abs(T_meta.share_v2_Nm(hl) - T_meta.share_seq_Nm(hl))), mean(T_meta.share_v2_Nm(hl) - T_meta.share_seq_Nm(hl)));
fprintf('HeavyLoad 10: angle_v2=%.6f deg, angle_seq=%.6f deg, max|diff|=%.6e deg\n', ...
    mean(T_meta.angle_v2_deg(hl)), mean(T_meta.angle_seq_deg(hl)), max(abs(T_meta.angle_v2_deg(hl) - T_meta.angle_seq_deg(hl))));

fprintf('\n=== SAME-COHORT SINGLE-FACTOR OBSERVER BANDWIDTH (fresh_001..040, Tp=15ms, wv=0) ===\n');
fprintf('lambda=60  rad/s: obs_tot=%.2f, obs_com=%.2f, obs_dif=%.2f Nm -> share_rms=%.2f Nm\n', ...
    mean(T_meta.obs_tot_lam60), mean(T_meta.obs_com_lam60), mean(T_meta.obs_dif_lam60), mean(T_meta.share_lam60_Nm));
fprintf('lambda=120 rad/s: obs_tot=%.2f, obs_com=%.2f, obs_dif=%.2f Nm -> share_rms=%.2f Nm\n', ...
    mean(T_meta.obs_tot_lam120), mean(T_meta.obs_com_lam120), mean(T_meta.obs_dif_lam120), mean(T_meta.share_v2_Nm));

out = struct('per_case', T_per_case, 'summary', T_summary, 'meta', T_meta);
end

function s = parse_bench(txt)
tok = regexp(txt, 'batch_mean_us=([0-9.]+)\s+per_step_mean_us=([0-9.]+)\s+p50_us=([0-9.]+)\s+p95_us=([0-9.]+)\s+p99_us=([0-9.]+)\s+p999_us=([0-9.]+)\s+max_us=([0-9.]+)\s+over_1ms=([0-9]+)', 'tokens', 'once');
assert(~isempty(tok), 'Failed to parse SIL_C_BENCH output: %s', txt);
s = struct('batch_mean_us',str2double(tok{1}), 'per_step_mean_us',str2double(tok{2}), ...
    'p50_us',str2double(tok{3}), 'p95_us',str2double(tok{4}), 'p99_us',str2double(tok{5}), ...
    'p999_us',str2double(tok{6}), 'max_us',str2double(tok{7}), 'over_1ms',str2double(tok{8}));
end
