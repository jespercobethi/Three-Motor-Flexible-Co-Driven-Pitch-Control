function [p,M,truecap,reported]=scenario_at(t,cfg)
% SIMULATOR ONLY. Never pass this struct or event times to a controller.
p=cfg.plant; s=cfg.scenario;
M=s.load_amplitude*(t>=s.load_time);
if isfield(s,'load_schedule'),M=value(s.load_schedule,t,'previous');end
truecap=p.Imax; reported=p.Imax;
if isfield(s,'capacity_schedule')
    mode='previous';if isfield(s,'capacity_interpolation'),mode=s.capacity_interpolation;end
    truecap=value(s.capacity_schedule,t,mode);
    reported=value(s.capacity_schedule,max(0,t-s.report_delay),mode);
end
if isfield(s,'friction_time')&&t>=s.friction_time,p.b=p.b.*s.friction_factor;end
end
function out=value(table,t,mode)
if t<=table(1,1),out=table(1,2:end);return;end
if t>=table(end,1),out=table(end,2:end);return;end
out=interp1(table(:,1),table(:,2:end),t,mode);
end
