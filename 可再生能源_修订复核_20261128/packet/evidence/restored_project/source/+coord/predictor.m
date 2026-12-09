function model=predictor(P)
% 11 states [q(3); beta; v(3); nu; Uact(3)], held Ucmd and Mload.
mass=diag([P.J.*P.N.^2 P.Jbeta]);
K=[diag(P.k) -P.k';-P.k sum(P.k)];
C=[diag(P.c) -P.c';-P.c sum(P.c)]+diag([P.b.*P.N.^2 P.bbeta]);
D=[eye(3);zeros(1,3)];
A=[zeros(4) eye(4) zeros(4,3);-mass\K -mass\C mass\D;zeros(3,8) -P.current_bandwidth*eye(3)];
B=[zeros(8,3);P.current_bandwidth*eye(3)]; E=[zeros(4,1);mass\[0;0;0;-1];zeros(3,1)];
F=expm([A B E;zeros(4,15)]*P.prediction_horizon);
Ct=[diag(P.k) -P.k' diag(P.c) -P.c' zeros(3)];
Cv=[zeros(3,4) eye(3) zeros(3,4)];
model=struct('A',A,'B',B,'E',E,'Ad',F(1:11,1:11),'Bd',F(1:11,12:14),...
    'Ed',F(1:11,15),'Ct',Ct,'Cv',Cv,'Bt',Ct*F(1:11,12:14),'Bv',Cv*F(1:11,12:14));
end
