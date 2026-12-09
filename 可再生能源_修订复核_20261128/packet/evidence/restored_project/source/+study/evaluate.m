function row=evaluate(r)
m=coord.metrics(r);row=m;row.case_id=r.cfg.scenario.name;row.method_id=r.cfg.method_id;
row.numeric_failure=false;row.optimization_failure=m.fallback_count>0;
row.current_failure=m.true_current_excess_after_grace_A>=2;
row.voltage_failure=m.voltage_peak_V>r.cfg.plant.Udc/sqrt(3)+1e-8;
row.speed_failure=m.motor_speed_peak_rpm>=600;
row.tracking_failure=m.angle_peak_deg>=3||m.tail_rmse_deg>=.2;
row.physical_failure=row.current_failure||row.voltage_failure||row.speed_failure;
row.failure=row.physical_failure||row.tracking_failure||row.optimization_failure;
row.status='PASS';if row.failure,row.status='FAIL';end
row.cost=m.angle_rmse_deg/.1+.2*m.capacity_share_rms_Nm/2000+.05*m.tau_peak_Nm/80000;
if row.failure,row.cost=row.cost+100;end
end
