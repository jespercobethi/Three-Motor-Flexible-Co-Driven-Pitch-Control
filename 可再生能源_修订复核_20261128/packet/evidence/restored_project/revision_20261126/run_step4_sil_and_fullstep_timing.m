function out = run_step4_sil_and_fullstep_timing()
%RUN_STEP4_SIL_AND_FULLSTEP_TIMING Clean single-process, single-thread timing & C99 SIL verification.
% Must be executed when CPU is idle (after Step 5 parallel workers exit).
% Part A: Single-thread MATLAB full-step vs solver-only timing across 40 paired fresh cases (240,000 steps):
%         - Original 27-face Static & Dynamic v1
%         - Analytic Closed-Form KKT Static, Dynamic v1, and Proposed Dynamic v2
%         - Exact numerical equivalence verification (max |U_analytic - U_27face|)
% Part B: Compiled ANSI C99 Software-in-the-Loop (SIL) verification & microsecond timing across
%         ALL 200 trajectories (1,200,000 complete 1 ms control steps; 5x batched = 6,000,000 steps):
%         - Static allocation, Dynamic v1, and Proposed Dynamic v2 (with bit-level MATLAB vs C check!)

root = 'E:/Three_motors_journal_recovery_20261124/restored_project';
addpath(fullfile(root, 'source'));
addpath(fullfile(root, 'revision_20261126'));
outdir = fullfile(root, 'revision_20261126', 'step4_sil_timing');
if ~isfolder(outdir), mkdir(outdir); end
cdir = fullfile(root, 'revision_20261126', 'c_sil');
cexe = fullfile(cdir, 'controller_sil.exe');
assert(isfile(cexe), 'Missing compiled C SIL binary: %s', cexe);

maxNumCompThreads(1);

cfg0 = pitch.parameters('train_ramp');
P_base = coord.defaults(cfg0.controller);
P_base.common_wc = 24; P_base.common_wo = 60; P_base.position_gain = 3.2;

% Load frozen v2 spec
S_p = load(fullfile(root, 'revision_20261126', 'step5_fresh_n200', 'frozen_protocol_v2.mat'), 'proto');
proto = S_p.proto;

P_v2 = P_base;
P_v2.observer_bandwidth = proto.v2_lambda;
P_v2.prediction_horizon = proto.v2_T_list(1);
P_v2.torque_weight      = proto.v2_wt;
P_v2.velocity_weight    = 0.0;
P_v2.move_weight        = proto.v2_wd;
P_v2.ext_mode           = 'dynamic_v2_mpca';
P_v2.v2_T_list          = proto.v2_T_list;
P_v2.v2_W_list          = proto.v2_W_list;

fprintf('=== [Step 4A] Single-Thread MATLAB Full-Step & Solver Timing (40 fresh cases = 240,000 steps) ===\n');
% Untimed warmup (1 trajectory)
wcfg = rev.sample_fresh(1); wcfg.controller = P_v2; wcfg.method = 'coordinated_qp'; wcfg.method_id = 'warmup';
rev.simulate_ext(wcfg);

n_mat = 40; % 10 per operating condition
t_orig_sta_sol  = zeros(n_mat*6000, 1); t_orig_sta_full = zeros(n_mat*6000, 1);
t_orig_v1_sol   = zeros(n_mat*6000, 1); t_orig_v1_full  = zeros(n_mat*6000, 1);
t_anal_sta_sol  = zeros(n_mat*6000, 1); t_anal_sta_full = zeros(n_mat*6000, 1);
t_anal_v1_sol   = zeros(n_mat*6000, 1); t_anal_v1_full  = zeros(n_mat*6000, 1);
t_anal_v2_sol   = zeros(n_mat*6000, 1); t_anal_v2_full  = zeros(n_mat*6000, 1);
max_diff_v1_U = 0; max_diff_sta_U = 0;

% Also store exact inputs/outputs on 40 fresh v2 trajectories for closed-loop C-SIL cross-check
in_v2_40 = zeros(19, n_mat*6000);
ref_U_v2_40 = zeros(3, n_mat*6000);

for s = 1:n_mat
    cfg_t = rev.sample_fresh(s);
    ix_r = ((s-1)*6000 + 1):(s*6000);

    % 1) Original 27-face Static
    c1 = cfg_t; c1.controller = P_base; c1.controller.use_prediction = false;
    c1.method = 'coordinated_qp'; c1.method_id = 'orig_sta';
    r1 = rev.simulate_ext(c1);
    t_orig_sta_sol(ix_r)  = [r1.motion.solve_seconds]' * 1e3;
    t_orig_sta_full(ix_r) = [r1.motion.full_step_seconds]' * 1e3;

    % 2) Analytic Static
    c2 = cfg_t; c2.controller = P_base; c2.controller.ext_mode = 'static_analytic';
    c2.method = 'coordinated_qp'; c2.method_id = 'anal_sta';
    r2 = rev.simulate_ext(c2);
    t_anal_sta_sol(ix_r)  = [r2.motion.solve_seconds]' * 1e3;
    t_anal_sta_full(ix_r) = [r2.motion.full_step_seconds]' * 1e3;
    u1 = vertcat(r1.motion.U_requested); u2 = vertcat(r2.motion.U_requested);
    max_diff_sta_U = max(max_diff_sta_U, max(abs(u1(:) - u2(:))));

    % 3) Original 27-face Dynamic v1
    c3 = cfg_t; c3.controller = P_base; c3.controller.use_prediction = true;
    c3.method = 'coordinated_qp'; c3.method_id = 'orig_v1';
    r3 = rev.simulate_ext(c3);
    t_orig_v1_sol(ix_r)  = [r3.motion.solve_seconds]' * 1e3;
    t_orig_v1_full(ix_r) = [r3.motion.full_step_seconds]' * 1e3;

    % 4) Analytic Dynamic v1
    c4 = cfg_t; c4.controller = P_base; c4.controller.ext_mode = 'dynamic_analytic';
    c4.method = 'coordinated_qp'; c4.method_id = 'anal_v1';
    r4 = rev.simulate_ext(c4);
    t_anal_v1_sol(ix_r)  = [r4.motion.solve_seconds]' * 1e3;
    t_anal_v1_full(ix_r) = [r4.motion.full_step_seconds]' * 1e3;
    u3 = vertcat(r3.motion.U_requested); u4 = vertcat(r4.motion.U_requested);
    max_diff_v1_U = max(max_diff_v1_U, max(abs(u3(:) - u4(:))));

    % 5) Proposed Analytic Dynamic v2
    c5 = cfg_t; c5.controller = P_v2;
    c5.method = 'coordinated_qp'; c5.method_id = 'anal_v2';
    r5 = rev.simulate_ext(c5);
    t_anal_v2_sol(ix_r)  = [r5.motion.solve_seconds]' * 1e3;
    t_anal_v2_full(ix_r) = [r5.motion.full_step_seconds]' * 1e3;

    % Pack v2 trajectory inputs & reference outputs for C-SIL bit-level verification
    every = round(cfg_t.numerics.motion_period / cfg_t.numerics.Ts);
    ix_c = 1:every:(numel(r5.t) - 1);
    t_ctrl = r5.t(ix_c);
    ref_b = zeros(6000,1); ref_v = zeros(6000,1);
    for k = 1:6000
        rr = pitch.reference(t_ctrl(k), cfg_t.scenario);
        ref_b(k) = rr.beta; ref_v(k) = rr.speed;
    end
    in_v2_40(:, ix_r) = [r5.measurements(ix_c,:), ref_b, ref_v, r5.capacity_reported(ix_c,:)]';
    ref_U_v2_40(:, ix_r) = vertcat(r5.motion.U_requested)';
end

fprintf('Analytic vs 27-Face Equivalence (240,000 steps): Static max|dU|=%.3e Nm, Dynamic v1 max|dU|=%.3e Nm\n', ...
    max_diff_sta_U, max_diff_v1_U);

mat_rows = [
    pack_t('MATLAB_Orig27_Static_SolverOnly',    t_orig_sta_sol);
    pack_t('MATLAB_Orig27_Static_FullStep',      t_orig_sta_full);
    pack_t('MATLAB_Orig27_DynV1_SolverOnly',     t_orig_v1_sol);
    pack_t('MATLAB_Orig27_DynV1_FullStep',       t_orig_v1_full);
    pack_t('MATLAB_Analytic_Static_SolverOnly',  t_anal_sta_sol);
    pack_t('MATLAB_Analytic_Static_FullStep',    t_anal_sta_full);
    pack_t('MATLAB_Analytic_DynV1_SolverOnly',   t_anal_v1_sol);
    pack_t('MATLAB_Analytic_DynV1_FullStep',     t_anal_v1_full);
    pack_t('MATLAB_Analytic_DynV2_SolverOnly',   t_anal_v2_sol);
    pack_t('MATLAB_Analytic_DynV2_FullStep',     t_anal_v2_full);
];
T_mat = struct2table(mat_rows);
writetable(T_mat, fullfile(outdir, 'matlab_fullstep_timing_40cases.csv'));
disp(T_mat);

fprintf('\n=== [Step 4B] Compiled C99 SIL Verification & Microsecond Timing ===\n');
sil_rows = [];

% 4B-1: Proposed Dynamic v2 on 40 fresh cases (240,000 steps, 25x batched = 6,000,000 steps!)
mdl_v2 = coord.predictor(P_v2);
pfile_v2 = fullfile(outdir, 'params_dynamic_v2.bin');
write_ctrl_params_bin(pfile_v2, P_v2, mdl_v2.Ct*mdl_v2.Ad, mdl_v2.Ct*mdl_v2.Ed, ...
    mdl_v2.Cv*mdl_v2.Ad, mdl_v2.Cv*mdl_v2.Ed, mdl_v2.Bt, mdl_v2.Bv, 1.0);
ifile_v2 = fullfile(outdir, 'inputs_v2_40.bin');
ofile_v2 = fullfile(outdir, 'outputs_v2_40.bin');
fi = fopen(ifile_v2, 'wb'); fwrite(fi, int32([n_mat, 6000]), 'int32'); fwrite(fi, in_v2_40, 'double'); fclose(fi);
[st_c, txt_c] = system(sprintf('"%s" "%s" "%s" "%s" 25', cexe, pfile_v2, ifile_v2, ofile_v2));
assert(st_c == 0, 'C SIL v2 failed: %s', txt_c);
fprintf('%s\n', strtrim(txt_c));
fo = fopen(ofile_v2, 'rb'); out_c = fread(fo, [6, n_mat*6000], 'double'); fclose(fo);
U_c = out_c(4:6, :); iq_c = out_c(1:3, :);
ref_iq_v2 = ref_U_v2_40 ./ (P_v2.N(:) .* P_v2.Kt(:));
sil_rows = [sil_rows; parse_sil_row('Dynamic_v2_Proposed_Fresh40', n_mat, n_mat*6000, U_c, ref_U_v2_40, iq_c, ref_iq_v2, txt_c)];
delete(ifile_v2); delete(ofile_v2);

% 4B-2: Frozen N=200 Static & Dynamic v1 (1,200,000 steps each, 5x batched = 6,000,000 steps!)
wf_dir = fullfile(root, 'regenerated_20261125', 'waveforms', 'formal');
mdl_v1 = coord.predictor(P_base);
for mode_idx = 1:2
    is_dyn = (mode_idx == 2);
    mtag = 'Static_N200'; mnum = 4;
    if is_dyn, mtag = 'Dynamic_v1_N200'; mnum = 5; end
    pfile = fullfile(outdir, sprintf('params_%s.bin', mtag));
    write_ctrl_params_bin(pfile, P_base, mdl_v1.Ct*mdl_v1.Ad, mdl_v1.Ct*mdl_v1.Ed, ...
        mdl_v1.Cv*mdl_v1.Ad, mdl_v1.Cv*mdl_v1.Ed, mdl_v1.Bt, mdl_v1.Bv, double(is_dyn));
    N_tr = 200; N_st = 6000;
    in_data = zeros(19, N_st*N_tr); ref_U = zeros(3, N_st*N_tr);
    for s = 1:N_tr
        S = load(fullfile(wf_dir, sprintf('test_s%03d_m%d.mat', s, mnum)), 'r'); r = S.r;
        every = round(r.cfg.numerics.motion_period / r.cfg.numerics.Ts);
        ix = 1:every:(numel(r.t) - 1); t_ctrl = r.t(ix);
        ref_b = zeros(N_st,1); ref_v = zeros(N_st,1);
        for k = 1:N_st
            rr = pitch.reference(t_ctrl(k), r.cfg.scenario);
            ref_b(k) = rr.beta; ref_v(k) = rr.speed;
        end
        col_ix = ((s-1)*N_st + 1):(s*N_st);
        in_data(:, col_ix) = [r.measurements(ix,:), ref_b, ref_v, r.capacity_reported(ix,:)]';
        ref_U(:, col_ix) = vertcat(r.motion.U_requested)';
    end
    ifile = fullfile(outdir, sprintf('in_%s.bin', mtag));
    ofile = fullfile(outdir, sprintf('out_%s.bin', mtag));
    fi = fopen(ifile, 'wb'); fwrite(fi, int32([N_tr, N_st]), 'int32'); fwrite(fi, in_data, 'double'); fclose(fi);
    [st_c, txt_c] = system(sprintf('"%s" "%s" "%s" "%s" 5', cexe, pfile, ifile, ofile));
    assert(st_c == 0, 'C SIL %s failed: %s', mtag, txt_c);
    fprintf('%s\n', strtrim(txt_c));
    fo = fopen(ofile, 'rb'); out_c = fread(fo, [6, N_st*N_tr], 'double'); fclose(fo);
    U_c = out_c(4:6, :); iq_c = out_c(1:3, :);
    ref_iq = ref_U ./ (P_base.N(:) .* P_base.Kt(:));
    sil_rows = [sil_rows; parse_sil_row(mtag, N_tr, N_tr*N_st, U_c, ref_U, iq_c, ref_iq, txt_c)]; %#ok<AGROW>
    delete(ifile); delete(ofile);
end

T_sil = struct2table(sil_rows);
writetable(T_sil, fullfile(outdir, 'c_sil_verification_and_timing.csv'));
disp(T_sil);
out = struct('matlab_timing',T_mat,'c_sil',T_sil,'max_diff_v1_U',max_diff_v1_U,'max_diff_sta_U',max_diff_sta_U);
save(fullfile(outdir, 'step4_sil_results.mat'), 'out', 'T_mat', 'T_sil', '-v7');
fprintf('Step 4 SIL & full-step timing DONE in %s\n', outdir);
end

function row = parse_sil_row(tag, n_tr, n_st, U_c, ref_U, iq_c, ref_iq, txt_c)
max_U = max(abs(U_c(:) - ref_U(:)));
rms_U = sqrt(mean((U_c(:) - ref_U(:)).^2));
max_iq = max(abs(iq_c(:) - ref_iq(:)));
fprintf('  C-SIL vs MATLAB (%s, %d steps): max|dU|=%.3e Nm, rms|dU|=%.3e Nm, max|diq|=%.3e A\n', ...
    tag, n_st, max_U, rms_U, max_iq);
tok = regexp(txt_c, 'batch_mean_us=([0-9.]+)\s+per_step_mean_us=([0-9.]+)\s+p50_us=([0-9.]+)\s+p95_us=([0-9.]+)\s+p99_us=([0-9.]+)\s+p999_us=([0-9.]+)\s+max_us=([0-9.]+)\s+over_1ms=([0-9]+)', 'tokens', 'once');
row = struct('mode',string(tag),'trajectories',n_tr,'steps',n_st, ...
    'max_U_diff_Nm',max_U,'rms_U_diff_Nm',rms_U,'max_iq_diff_A',max_iq, ...
    'c_batch_mean_us',str2double(tok{1}),'c_per_step_mean_us',str2double(tok{2}), ...
    'c_p50_us',str2double(tok{3}),'c_p95_us',str2double(tok{4}),'c_p99_us',str2double(tok{5}), ...
    'c_p999_us',str2double(tok{6}),'c_max_us',str2double(tok{7}),'c_over_1ms',str2double(tok{8}));
end

function write_ctrl_params_bin(filepath, P, CtAd, CtEd, CvAd, CvEd, Bt, Bv, use_pred)
Jeq = P.Jbeta + sum(P.J .* P.N.^2);
scale = max(1, max(P.N .* P.Kt .* P.Imax));
dt = 0.001;
obs_a = exp(-P.observer_bandwidth * dt);
obs_gain = -expm1(-P.observer_bandwidth * dt) / dt;
vec = [
    P.p;
    P.J(:); P.b(:); P.N(:); P.k(:); P.c(:); P.psi(:); P.Ld(:); P.Lq(:); P.Kt(:); P.Imax(:);
    P.Jbeta; P.bbeta; Jeq; scale;
    dt;
    P.observer_bandwidth; P.common_wo; P.common_wc; P.position_gain;
    P.governor_gain; P.governor_recovery; P.governor_accel; P.max_pitch_rate;
    P.slew(:);
    P.share_weight; P.torque_weight; P.velocity_weight; P.move_weight; P.velocity_scale;
    use_pred;
    reshape(CtAd', [], 1); CtEd(:);
    reshape(CvAd', [], 1); CvEd(:);
    reshape(Bt', [], 1);   reshape(Bv', [], 1);
    obs_a; obs_gain
];
f = fopen(filepath, 'wb'); fwrite(f, vec, 'double'); fclose(f);
end

function r = pack_t(name, v_ms)
r = struct('label',string(name),'n_calls',numel(v_ms), ...
    'mean_ms',mean(v_ms),'p50_ms',q_lin(v_ms,0.50),'p95_ms',q_lin(v_ms,0.95), ...
    'p99_ms',q_lin(v_ms,0.99),'max_ms',max(v_ms),'over_1ms',sum(v_ms > 1.0));
end

function q = q_lin(v, p)
v = sort(v(:)); n = numel(v); pos = 1 + (n-1)*p; lo = floor(pos); hi = ceil(pos);
q = v(lo) + (pos - lo)*(v(hi) - v(lo));
end
