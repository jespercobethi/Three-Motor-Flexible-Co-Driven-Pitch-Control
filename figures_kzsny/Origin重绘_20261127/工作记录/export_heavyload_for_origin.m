function export_heavyload_for_origin()
% Replays ONLY the exact existing fresh_003 frozen case for figure export.
% No controller tuning, new sample generation, or N200 statistical estimation.
root = 'E:/Three_motors_journal_recovery_20261124/restored_project';
out = 'E:/ChatGPT/三电机驱动/figures_kzsny/Origin重绘_20261127/data';
addpath(fullfile(root,'source')); addpath(fullfile(root,'revision_20261126'));
S=load(fullfile(root,'revision_20261126','step5_fresh_n200','frozen_protocol_v2.mat'),'proto');
proto=S.proto;
cfg0=pitch.parameters('train_ramp'); P_raw=cfg0.controller;
P_base=coord.defaults(P_raw); P_base.common_wc=24; P_base.common_wo=60; P_base.position_gain=3.2;
P_ms=P_raw;P_ms.wc=24;P_ms.position_gain=3.2;P_ms.capacity_projection=true;
P_sta=P_base;P_sta.ext_mode='static_analytic';
P_ma=P_base;P_ma.ext_mode='ma2025_hkelm';P_ma.hkelm_model=proto.hkelm_model;
P_ma.ma_wT=proto.ma_wT;P_ma.ma_ww=proto.ma_ww;P_ma.ma_wdu=proto.ma_wdu;P_ma.ma_solver='deterministic';
P_kah=P_base;P_kah.ext_mode='kahsay2026_ido';P_kah.ido_bandwidth=proto.kah_w_ido;P_kah.ido_kd=proto.kah_kd;P_kah.ido_kp=0;
P_dyn=P_base;P_dyn.ext_mode='dynamic_v2_mpca';P_dyn.observer_bandwidth=proto.v2_lambda;
P_dyn.v2_T_list=proto.v2_T_list;P_dyn.v2_W_list=proto.v2_W_list;
P_dyn.torque_weight=proto.v2_wt;P_dyn.velocity_weight=0;P_dyn.move_weight=proto.v2_wd;
ids={'master_torque_pi','static_capacity_ladrc','ma2025_hkelm','kahsay2026_ido','dynamic_v2_mpca'};
settings={P_ms,P_sta,P_ma,P_kah,P_dyn};results=cell(1,5);scores=cell(1,5);
cfg=rev.sample_fresh(3);
for k=1:5
    c=cfg;c.method_id=ids{k};c.controller=settings{k};
    if k==1,c.method='master_torque_pi';else,c.method='coordinated_qp';end
    fprintf('REPLAY_START %s\n',ids{k});
    results{k}=rev.simulate_ext(c);scores{k}=study.evaluate(results{k});
    fprintf('REPLAY_DONE %s share_RMS=%.12g angle_RMSE=%.12g\n',ids{k},scores{k}.capacity_share_rms_Nm,scores{k}.angle_rmse_deg);
end
r=results{5};t=r.t;rho=r.capacity_reported./max(sum(r.capacity_reported,2),eps);
T=table(t,r.beta_ref*180/pi,results{1}.beta*180/pi,r.beta*180/pi,'VariableNames',{'Time','Reference_deg','Master_deg','Dynamic_deg'});
for k=1:5
    dev=sqrt(mean((results{k}.tau-rho.*sum(results{k}.tau,2)).^2,2));
    T.(['Share_' num2str(k) '_Nm'])=dev;
end
for j=1:3
    T.(['Tau' num2str(j) '_Nm'])=r.tau(:,j);
    T.(['Target' num2str(j) '_Nm'])=rho(:,j).*sum(r.tau,2);
end
writetable(T,fullfile(out,'heavyload_states_all_points.csv'));
tc=[r.motion.t]';C=table(tc,[r.motion.beta_governed]'*180/pi,[r.motion.request]',[r.motion.feasible]',[r.motion.authority]',...
 'VariableNames',{'Time','Governed_deg','Request_Nm','Feasible_Nm','Authority'});
writetable(C,fullfile(out,'heavyload_control_all_points.csv'));
expected=readtable(fullfile(root,'revision_v2_final_20261126','figures_and_alignment','fresh_003_traceable_summary.csv'),'TextType','string');
summary=cell(5,6);
for k=1:5
 row=expected(expected.method_id==string(ids{k}),:);
 assert(height(row)==1,'Missing reference case summary');
 a=scores{k};
 assert(abs(a.angle_rmse_deg-row.angle_rmse_deg)<1e-9,'Angle metric drift');
 assert(abs(a.capacity_share_rms_Nm-row.share_rms_Nm)<1e-4,'Share metric drift');
 summary(k,:)={ids{k},a.angle_rmse_deg,a.capacity_share_rms_Nm,row.angle_rmse_deg,row.share_rms_Nm,true};
end
writetable(cell2table(summary,'VariableNames',{'Method','Angle_RMSE','Share_RMS','Reference_Angle','Reference_Share','Matches'}),fullfile(out,'single_case_replay_checks.csv'));
save(fullfile(out,'single_case_replay_full.mat'),'results','scores','cfg','ids','-v7.3');
fprintf('EXPORT_PASS: %d state points, %d control points, all five stored metric records match.\n',height(T),height(C));
end
