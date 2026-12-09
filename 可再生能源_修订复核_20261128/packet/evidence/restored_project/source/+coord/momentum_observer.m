function [tau,s]=momentum_observer(y,P,s,dt)
% Exact first-order filter for piecewise-linear MEASURED nominal momentum.
% p_dot=f-tau; tauhat_dot=lambda*(tau-tauhat) under nominal parameters.
% No plant constants or branch torque are arguments. No raw acceleration output.
p=P.J.*P.N.*y.omega;
Te=1.5*P.p*(P.psi.*y.iq+(P.Ld-P.Lq).*y.id.*y.iq);
f=P.N.*Te-P.b.*P.N.*y.omega;
if isempty(s)
    s=struct('p',p,'f',f,'tau',P.k.*(y.theta./P.N-y.beta)+P.c.*(y.omega./P.N-y.beta_dot));
else
    a=exp(-P.observer_bandwidth*dt); gain=-expm1(-P.observer_bandwidth*dt)/dt;
    s.tau=a*s.tau+(1-a)*(f+s.f)/2-gain*(p-s.p);
    s.p=p; s.f=f;
end
tau=s.tau;
end
