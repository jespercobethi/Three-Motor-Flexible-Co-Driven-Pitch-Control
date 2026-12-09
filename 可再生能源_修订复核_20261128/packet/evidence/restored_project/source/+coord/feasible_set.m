function f=feasible_set(request,previous,cap,slew,dt)
% Physical/reported bound priority; then slew, then tracking request.
previous=previous(:); slew=slew(:); lo=cap.lower(:); hi=cap.upper(:);
assert(numel(previous)==3&&numel(slew)==3,'coord:dimension','Three branches required');
assert(isscalar(request)&&isfinite(request)&&isscalar(dt)&&isfinite(dt)&&dt>0&&...
    all(isfinite([previous;slew;lo;hi]))&&all(slew>=0)&&all(lo<=hi),...
    'coord:feasible','Invalid feasible-set input');
l=max(lo,previous-slew*dt); u=min(hi,previous+slew*dt);
relaxed=l>u;
% If a sudden report makes the prior command infeasible, jump to nearest bound.
closest=max(min(previous,hi),lo); l(relaxed)=closest(relaxed); u(relaxed)=closest(relaxed);
total=max(min(request,sum(u)),sum(l));
direction=max(hi,0); if request<0, direction=max(-lo,0); end
rho=zeros(3,1); if sum(direction)>0, rho=direction/sum(direction); end
f=struct('lower',l,'upper',u,'total',total,'requested_total',request,'rho',rho,...
    'slew_relaxed',relaxed,'request_shortfall',request-total,...
    'all_unavailable',all(lo==0 & hi==0));
end
