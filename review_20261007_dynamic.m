% Separate fresh MATLAB process: actual matching frozen dynamic 6s replay.
root='D:/Three motors journal';out=fullfile(root,'docs','reviews','20261007');
savedPath=path;restore=onCleanup(@()path(savedPath));addpath(fullfile(root,'source'),root);
formal=fullfile(root,'results','s6_formal_20260930_172819_449');
prior=load(fullfile(formal,'test_s001_m5.mat'),'r');cfg=prior.r.cfg;
regenerated=pitch.simulate(cfg);m=study.evaluate(regenerated);oldm=study.evaluate(prior.r);
dx=max(abs(regenerated.x(:)-prior.r.x(:)));dtau=max(abs(regenerated.tau(:)-prior.r.tau(:)));
da=abs(m.angle_rmse_deg-oldm.angle_rmse_deg);ds=abs(m.capacity_share_rms_Nm-oldm.capacity_share_rms_Nm);
valid=isequal(regenerated.t,prior.r.t)&&dx<1e-9&&dtau<1e-6&&da<1e-9&&ds<1e-6;
row=struct('label','test_s001_m5','duration_s',regenerated.t(end),'state_max_abs_error',dx,...
 'tau_max_abs_error_Nm',dtau,'angle_metric_abs_error_deg',da,'share_metric_abs_error_Nm',ds,'pass',valid);
writetable(struct2table(row),fullfile(out,'independent_dynamic_full_replay.csv'));
save(fullfile(out,'independent_replay_test_s001_m5.mat'),'regenerated','m','row','-v7');
fprintf('AUDIT independent full replay dynamic: state %.12g; tau %.12g; angle %.12g; share %.12g; PASS=%d\n',dx,dtau,da,ds,valid);
assert(valid,'review:dynamicReplay','Actual comparison to frozen full trace failed; all differences saved');
