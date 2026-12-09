function run_step5_fresh_n200_merge(num_workers)
%RUN_STEP5_FRESH_N200_MERGE Merge fresh independent N=200 (seed 970400) 10-method cohort
% and run complete paired statistics: 2000-replicate bootstrap 95% CI, Wilcoxon signed-rank p,
% Holm-Bonferroni adjusted p, Cohen's dz, per-condition breakdown, and observer accuracy comparison.

root = 'E:/Three_motors_journal_recovery_20261124/restored_project';
addpath(fullfile(root, 'source'));
addpath(fullfile(root, 'revision_20261126'));

base_dir = fullfile(root, 'revision_20261126', 'step5_fresh_n200');
shard_dir = fullfile(base_dir, 'shards');

T_all = table();
T_obs = table();
for w = 1:num_workers
    f1 = fullfile(shard_dir, sprintf('shard_%02d_metrics.csv', w));
    f2 = fullfile(shard_dir, sprintf('shard_%02d_obs.csv', w));
    assert(isfile(f1) && isfile(f2), 'Missing shard %d', w);
    T_all = [T_all; readtable(f1, 'TextType', 'string')]; %#ok<AGROW>
    T_obs = [T_obs; readtable(f2, 'TextType', 'string')]; %#ok<AGROW>
end
T_all = sortrows(T_all, {'sample_index', 'method_id'});
T_obs = sortrows(T_obs, {'sample', 'method_id'});
assert(height(T_all) == 2000, 'Expected 2000 rows (200x10), got %d', height(T_all));
writetable(T_all, fullfile(base_dir, 'fresh_n200_all_10methods_metrics.csv'));
writetable(T_obs, fullfile(base_dir, 'fresh_n200_observer_accuracy.csv'));

all_methods = {
    'master_torque_pi',       '限幅投影主从PI';
    'legacy_v2_adapted',      '限幅投影偏差耦合';
    'equal_torque_pi',        '限幅投影转矩均衡PI';
    'static_capacity_ladrc',  '同外环静态分配(WLS-CA)';
    'he2024_adrc_cc',         '贺虎成(2024)ADRC交叉耦合';
    'jing2023_dca',           'Jing(2023)动态加权DCA-QP';
    'ma2025_hkelm',           '马炳图(2025)HKELM预测同步';
    'kahsay2026_ido',         'Kahsay(2026)IDO导数阻尼';
    'dynamic_v1_orig',        '本文动态分配v1(原版)';
    'dynamic_v2_mpca',        '本文改进动态分配v2(MPCA)';
};

cls_names = {'Normal','Derating','HeavyLoad','Delay'};
sum_rows = [];
cond_rows = [];

for m = 1:size(all_methods, 1)
    mid = string(all_methods{m, 1});
    mlab = string(all_methods{m, 2});
    sub = sortrows(T_all(T_all.method_id == mid, :), 'sample_index');
    assert(height(sub) == 200, 'Method %s count %d ~= 200', mid, height(sub));

    sum_rows = [sum_rows; struct( ...
        'method_id', mid, 'label', mlab, 'n', 200, ...
        'angle_rmse_mean_deg', mean(sub.angle_rmse_deg), ...
        'angle_rmse_std_deg',  std(sub.angle_rmse_deg), ...
        'share_rms_mean_Nm',   mean(sub.capacity_share_rms_Nm), ...
        'share_rms_std_Nm',    std(sub.capacity_share_rms_Nm), ...
        'tau_peak_mean_kNm',   mean(sub.tau_peak_Nm)/1e3, ...
        'tau_peak_max_kNm',    max(sub.tau_peak_Nm)/1e3, ...
        'excess_peak_A',       max(sub.true_current_excess_peak_A), ...
        'excess_post_A',       max(sub.true_current_excess_after_grace_A), ...
        'excess_int_As',       max(sub.excess_integral_A_s), ...
        'failures',            sum(sub.failure))]; %#ok<AGROW>

    for c = 1:4
        sc = sub(sub.class == c, :);
        cond_rows = [cond_rows; struct('method_id',mid,'label',mlab,'class',cls_names{c}, ...
            'share_rms_mean_Nm',mean(sc.capacity_share_rms_Nm), ...
            'angle_rmse_mean_deg',mean(sc.angle_rmse_deg), ...
            'tau_peak_mean_kNm',mean(sc.tau_peak_Nm)/1e3)]; %#ok<AGROW>
    end
end
T_sum = struct2table(sum_rows);
T_cond = struct2table(cond_rows);
writetable(T_sum, fullfile(base_dir, 'summary_10methods_fresh_N200.csv'));
writetable(T_cond, fullfile(base_dir, 'summary_by_condition_fresh_N200.csv'));
fprintf('\n=== Fresh Independent N=200 (Seed 970400) — All 10 Methods Summary ===\n');
disp(T_sum);

% Paired comparisons: dynamic_v2_mpca minus each of the 9 comparators
sub_v2 = sortrows(T_all(T_all.method_id == "dynamic_v2_mpca", :), 'sample_index');
B = 2000;
rng(970999, 'twister');
idx_boot = 1 + floor(200 * rand(200, B));

pair_rows = [];
for m = 1:9
    mid = string(all_methods{m, 1});
    sub_c = sortrows(T_all(T_all.method_id == mid, :), 'sample_index');
    for met_i = 1:3
        if met_i == 1
            mname = "capacity_share_rms_Nm";
            vd = sub_v2.capacity_share_rms_Nm; vc = sub_c.capacity_share_rms_Nm;
        elseif met_i == 2
            mname = "angle_rmse_deg";
            vd = sub_v2.angle_rmse_deg; vc = sub_c.angle_rmse_deg;
        else
            mname = "tau_peak_Nm";
            vd = sub_v2.tau_peak_Nm; vc = sub_c.tau_peak_Nm;
        end
        d = vd - vc;
        boot_m = mean(d(idx_boot), 1);
        ci = q_lin(boot_m, [0.025, 0.975]);
        dz = mean(d) / max(std(d, 0), eps);
        p_wil = wilcoxon_p(d);
        pair_rows = [pair_rows; struct('comparator',mid,'metric',mname, ...
            'mean_diff',mean(d),'std_diff',std(d,0),'rel_change_pct',100*mean(d)/mean(vc), ...
            'ci_lo_95',ci(1),'ci_hi_95',ci(2),'cohens_dz',dz, ...
            'worsened_of_200',sum(d > 0),'wilcoxon_p',p_wil,'holm_p',NaN)]; %#ok<AGROW>
    end
end
T_pair = struct2table(pair_rows);
for mname = ["capacity_share_rms_Nm", "angle_rmse_deg", "tau_peak_Nm"]
    mask = T_pair.metric == mname;
    T_pair.holm_p(mask) = holm_adjust(T_pair.wilcoxon_p(mask));
end
writetable(T_pair, fullfile(base_dir, 'paired_comparisons_v2_holm_fresh_N200.csv'));
fprintf('\n=== Paired Comparisons (Dynamic v2 minus Comparator, Fresh N=200, Holm-Bonferroni) ===\n');
disp(T_pair(T_pair.metric ~= "tau_peak_Nm", :));

% Observer accuracy comparison (Momentum-Diff vs IDO on fresh N=200)
om = sortrows(T_obs(T_obs.method_id == "dynamic_v2_mpca", :), 'sample');
oi = sortrows(T_obs(T_obs.method_id == "kahsay2026_ido", :), 'sample');
T_obs_sum = table( ...
    ["Momentum_Diff_120rad"; "Kahsay2026_IDO"], ...
    [mean(om.obs_total_rms_Nm); mean(oi.obs_total_rms_Nm)], ...
    [mean(om.obs_common_rms_Nm); mean(oi.obs_common_rms_Nm)], ...
    [mean(om.obs_diff_rms_Nm); mean(oi.obs_diff_rms_Nm)], ...
    'VariableNames', {'Observer','Total_RMS_Nm','Common_RMS_Nm','Diff_RMS_Nm'});
writetable(T_obs_sum, fullfile(base_dir, 'observer_comparison_fresh_N200.csv'));
fprintf('\n=== Observer Accuracy Comparison (Fresh N=200) ===\n');
disp(T_obs_sum);

fprintf('Step 5 Fresh N=200 merge & statistics DONE in %s\n', base_dir);
end

function q = q_lin(v, prob)
v = sort(v(:)); n = numel(v); q = nan(size(prob));
for j = 1:numel(prob)
    pos = 1 + (n-1)*prob(j); lo = floor(pos); hi = ceil(pos);
    q(j) = v(lo) + (pos - lo)*(v(hi) - v(lo));
end
end

function p = wilcoxon_p(d)
d = d(d ~= 0); n = numel(d);
if n == 0, p = 1; return; end
[~, ord] = sort(abs(d));
ranks = zeros(n, 1); ranks(ord) = 1:n;
W_pos = sum(ranks(d > 0));
mu = n*(n+1)/4; sd = sqrt(n*(n+1)*(2*n+1)/24);
z = (abs(W_pos - mu) - 0.5) / sd;
p = erfc(z / sqrt(2));
end

function padj = holm_adjust(pvals)
m = numel(pvals); [ps, ord] = sort(pvals); adj = zeros(m, 1);
for i = 1:m
    adj(i) = min(1, ps(i) * (m - i + 1));
    if i > 1, adj(i) = max(adj(i), adj(i-1)); end
end
padj = zeros(m, 1); padj(ord) = adj;
end
