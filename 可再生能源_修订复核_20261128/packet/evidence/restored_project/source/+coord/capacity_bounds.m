function cap=capacity_bounds(reported_positive_A,reported_negative_A,nominal)
% Current-derived NOMINAL drive-torque bounds, not speed/voltage feasibility.
ip=reported_positive_A(:); in=reported_negative_A(:);
gain=nominal.N(:).*nominal.Kt(:);
assert(numel(ip)==3&&numel(in)==3&&numel(gain)==3,'coord:dimension','Three branches required');
assert(all(isfinite([ip;in;gain]))&&all(ip>=0)&&all(in>=0)&&all(gain>0),...
    'coord:capacity','Invalid reported current bounds or nominal torque conversion');
cap=struct('lower',-gain.*in,'upper',gain.*ip,'nominal_gain',gain,...
    'information','reported current limits + nominal Kt/N only');
end
