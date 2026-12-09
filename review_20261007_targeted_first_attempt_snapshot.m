% Independent read-only audit of delivered research artifacts and live code.
root='D:/Three motors journal'; output=fullfile(root,'docs','reviews','20261007');
savedPath=path;restorePath=onCleanup(@()path(savedPath));addpath(fullfile(root,'source'),root);
findings=struct('name',{},'pass',{},'value',{},'criterion',{});
s95=fullfile(root,'results','s95_pi_lowerbound_full_20261002_141721_894');
b=load(fullfile(s95,'frozen_selection.mat'),'selected');P=b.selected{3};
cap=coord.capacity_bounds([80 80 48],[80 80 48],P);
[U1,s1,d1]=coord.allocate_observer_pi(110000,[50000;50000;10000],cap,P,.001,zeros(3,1),[]);
Pwide=P;Pwide.slew=1e9*ones(3,1);
[U2,s2,d2]=coord.allocate_observer_pi(60000,U1,cap,Pwide,.001,zeros(3,1),s1);
pure=coord.project_box_sum(d2.feasible.rho*d2.feasible.total,d2.feasible.lower,d2.feasible.upper,d2.feasible.total);
zeroDeviation=max(abs(U2-pure));zeroIntegral=max(abs(s1.integral));
findings(end+1)=struct('name','zero_gains_remain_pure_feedforward_after_constraint',...
 'pass',zeroDeviation<1e-6&&zeroIntegral<1e-9,'value',zeroDeviation,...
 'criterion','Kp=Ki=0 must not accumulate backcalculation memory that changes later feasible feedforward');
fprintf('AUDIT zero_endpoint_integral=%.12g Nm; next_feasible_deviation=%.12g Nm\n',zeroIntegral,zeroDeviation);
raw=load(fullfile(s95,'phase95_test_s002_m3.mat'),'r');
I=vertcat(raw.r.motion.torque_pi_integral_Nm);actualPeak=max(abs(I(:)));
findings(end+1)=struct('name','saved_zero_endpoint_has_zero_integral',...
 'pass',actualPeak<1e-9,'value',actualPeak,'criterion','Saved phase95 sample2 method3 should have no integral if pure static endpoint claimed');
fprintf('AUDIT saved_phase95_zero_endpoint_sample2_integral_peak=%.12g Nm\n',actualPeak);

reproduced=strtrim(fileread(fullfile(root,'results','LATEST_S7_REPRODUCE.txt')));
frozen94=fullfile(root,'results','s6_observer_pi_full_20261001_124335_395');
new94=readtable(fullfile(reproduced,'paper','phase94_n40','paired_comparisons.csv'),'TextType','string');
old94=readtable(fullfile(frozen94,'paired_comparisons.csv'),'TextType','string');
expected=old94(strcmp(old94.comparisonKind,'primary')&strcmp(old94.metric,'capacity_share_rms_Nm'),:);
new= new94(strcmp(new94.comparisonKind,'primary')&strcmp(new94.metric,'capacity_share_rms_Nm'),:);
if isempty(new),new=new94(1:0,:);end
hasPrimary=height(new)==1;
findings(end+1)=struct('name','phase94_primary_label_not_truncated','pass',hasPrimary,'value',height(new),...
 'criterion','Rebuilt comparisonKind must contain full primary label');
first=new94(strcmp(new94.metric,'capacity_share_rms_Nm'),:);first=first(1,:);
mappingOK=strcmp(first.methodA,expected.dynamicMethod)&&strcmp(first.methodB,expected.comparatorMethod);
delta94=abs(first.meanDifference-expected.meanDifference);
findings(end+1)=struct('name','phase94_rebuilt_primary_matches_frozen',...
 'pass',mappingOK&&delta94<1e-6,'value',delta94,'criterion','Primary is dynamic minus observer PI, including sign and numeric equality');
fprintf('AUDIT phase94 rebuilt primary %.12g; expected %.12g; difference %.12g Nm\n',first.meanDifference,expected.meanDifference,delta94);

formal=fullfile(root,'results','s6_formal_20260930_172819_449');
cfgs=load(fullfile(formal,'paired_configs.mat'),'jobs','labels');
replay=readtable(fullfile(reproduced,'replay_checks.csv'),'TextType','string');
remeasuredIndices=[4 5 9 10 14 15 19 20];
matched=sum(ismember(string(replay.label),string(cfgs.labels(remeasuredIndices))));
findings(end+1)=struct('name','delivered_replay_rows_have_comparison_reference',...
 'pass',matched==height(replay),'value',matched,...
 'criterion','Replay should compare original full trajectory, rather than replace missing comparison errors with zero');
fprintf('AUDIT delivered replay rows with available comparison reference=%d/%d\n',matched,height(replay));

% Independently replay the actual frozen static and dynamic first formal sample.
replayRows=struct('label',{},'duration_s',{},'state_max_abs_error',{},'tau_max_abs_error_Nm',{},...
 'angle_metric_abs_error_deg',{},'share_metric_abs_error_Nm',{},'pass',{});
for k=[4 5]
 cfg=cfgs.jobs{k};prior=load(fullfile(formal,[cfgs.labels{k} '.mat']),'r');
 regenerated=pitch.simulate(cfg);m=study.evaluate(regenerated);oldm=study.evaluate(prior.r);
 dx=max(abs(regenerated.x(:)-prior.r.x(:)));dtau=max(abs(regenerated.tau(:)-prior.r.tau(:)));
 da=abs(m.angle_rmse_deg-oldm.angle_rmse_deg);ds=abs(m.capacity_share_rms_Nm-oldm.capacity_share_rms_Nm);
 valid=isequal(regenerated.t,prior.r.t)&&dx<1e-9&&dtau<1e-6&&da<1e-9&&ds<1e-6;
 replayRows(end+1)=struct('label',cfgs.labels{k},'duration_s',regenerated.t(end),...
  'state_max_abs_error',dx,'tau_max_abs_error_Nm',dtau,'angle_metric_abs_error_deg',da,...
  'share_metric_abs_error_Nm',ds,'pass',valid);
 save(fullfile(output,['independent_replay_' cfgs.labels{k} '.mat']),'regenerated','m','-v7');
 fprintf('AUDIT independent full replay %s: state %.12g; tau %.12g; pass %d\n',cfgs.labels{k},dx,dtau,valid);
end
writetable(struct2table(replayRows),fullfile(output,'independent_full_replay.csv'));

% Audit all submitted phase95 configs and row identities without new simulations.
c95=load(fullfile(s95,'paired_configs.mat'),'jobs','labels');
T=readtable(fullfile(s95,'paired_metrics.csv'),'TextType','string');
pairOK=height(T)==120;isolated=true;
for k=1:120
 pairOK=pairOK&&strcmp(T.case_id(k),c95.jobs{k}.scenario.name)&&strcmp(T.method_id(k),c95.jobs{k}.method_id);
 m=mod(k-1,3)+1;j=floor((k-1)/3)*3+1;
 isolated=isolated&&isequal(c95.jobs{k}.controller,b.selected{m})&&...
  isequal(c95.jobs{k}.plant,c95.jobs{j}.plant)&&isequal(c95.jobs{k}.measurement,c95.jobs{j}.measurement)&&...
  isequal(c95.jobs{k}.scenario,c95.jobs{j}.scenario);
end
findings(end+1)=struct('name','phase95_saved_pairing_and_nominal_isolation',...
 'pass',pairOK&&isolated,'value',double(pairOK&&isolated),'criterion','120 rows match saved job identities; true parameters/scenario/noise paired; nominal parameters fixed');
findings(end+1)=struct('name','independent_full_static_dynamic_replays',...
 'pass',all([replayRows.pass]),'value',sum([replayRows.pass]),'criterion','Actual matching frozen static full6s trace; dynamic replay in a separate fresh process');
writetable(struct2table(findings),fullfile(output,'targeted_audit_checks.csv'));
save(fullfile(output,'targeted_audit.mat'),'findings','zeroDeviation','zeroIntegral','actualPeak','delta94','matched','replayRows','-v7');
fprintf('TARGETED AUDIT: %d/%d checks satisfied (failures are review findings, not omitted).\n',sum([findings.pass]),numel(findings));

