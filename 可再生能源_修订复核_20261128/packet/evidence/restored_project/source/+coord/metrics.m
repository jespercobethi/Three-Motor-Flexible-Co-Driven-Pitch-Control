function m=metrics(r)
m=pitch.compute_metrics(r);I=hypot(r.x(:,3:4:12),r.x(:,4:4:12));
excess=max(I-r.capacity_true,0); keep=r.t>=.05;
% Frozen transient protocol: evaluate full peaks plus sustained excess after 10 ms.
table=r.cfg.scenario.capacity_schedule;
if ~isfield(r.cfg.scenario,'capacity_interpolation')
    for j=2:size(table,1),keep=keep&~(r.t>=table(j,1)&r.t<table(j,1)+.01);end
end
tail=r.t>=r.t(end)-1;e=(r.beta-r.beta_ref)*180/pi;
m.tail_rmse_deg=sqrt(mean(e(tail).^2));m.true_current_excess_peak_A=max(excess(:));
v=excess(keep,:);m.true_current_excess_after_grace_A=max(v(:));
m.excess_integral_A_s=sum(excess(:))*r.cfg.numerics.Ts;
m.local_reference_violation_A=max([0;reshape(abs(r.iq_ref)-r.capacity_true(1:end-1,:),[],1)]);
m.drive_limit_delay_A=max(abs(r.iq_ref_requested(:)-r.iq_ref(:)));
m.energy_input_J=sum(r.sampled_power(1:end-1,1))*r.cfg.numerics.Ts;
m.fallback_count=0;m.constraint_residual_Nm=0;m.shortfall_impulse_Nms=0;m.solver_p95_ms=NaN;
rho=r.capacity_reported./max(sum(r.capacity_reported,2),eps);
share=r.tau-rho.*sum(r.tau,2);m.capacity_share_rms_Nm=sqrt(mean(share(:).^2));
if strcmp(r.cfg.method,'coordinated_qp')
    d=r.motion;m.fallback_count=sum([d.fallback]);m.constraint_residual_Nm=max([[d.sum_residual] [d.bound_violation]]);
    m.shortfall_impulse_Nms=sum(abs([d.shortfall]))*r.cfg.numerics.motion_period;
    times=sort([d.solve_seconds]*1e3);m.solver_p95_ms=times(ceil(.95*numel(times)));
    ix=1:round(r.cfg.numerics.motion_period/r.cfg.numerics.Ts):numel(r.t)-1;
    er=vertcat(d.estimated_branch_torque)-r.tau(ix,:);m.observer_rmse_Nm=sqrt(mean(er(:).^2));
else,m.observer_rmse_Nm=NaN;end
end
