function [dx,d]=plant_rhs(~,x,u,p,Mload)
% One coupled 14-state RHS. Motor side theta/omega; branch torque output side.
n=p.n; z=reshape(x(1:4*n),4,n); beta=x(end-1); nu=x(end);
theta=z(1,:); w=z(2,:); id=z(3,:); iq=z(4,:);
delta=theta./p.N-beta; dv=w./p.N-nu;
tau=p.k.*delta+p.c.*dv;
Te=1.5*p.p*(p.psi.*iq+(p.Ld-p.Lq).*id.*iq);
we=p.p*w;
dz=[w; (Te-tau./p.N-p.b.*w)./p.J;...
    (u(1,:)-p.Rs.*id+we.*p.Lq.*iq)./p.Ld;...
    (u(2,:)-p.Rs.*iq-we.*(p.Ld.*id+p.psi))./p.Lq];
dx=[dz(:);nu;(sum(tau)-Mload-p.bbeta*nu)/p.Jbeta];
if nargout>1
    d=struct('tau',tau,'Te',Te,'delta',delta,'delta_dot',dv,...
        'U',p.N.*Te,'electrical_power',1.5*sum(sum(u.*[id;iq])),...
        'loss',1.5*sum(p.Rs.*(id.^2+iq.^2))+sum(p.b.*w.^2)+...
            sum(p.c.*dv.^2)+p.bbeta*nu^2,'load_power',Mload*nu);
end
end
