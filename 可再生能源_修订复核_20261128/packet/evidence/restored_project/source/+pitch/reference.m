function r=reference(t,s)
if isfield(s,'reference_segments')
    r=struct('beta',0,'speed',0);
    for j=1:size(s.reference_segments,1)
        a=s.reference_segments(j,:);
        ss=struct('reference_start',a(1),'reference_duration',a(2),'reference_amplitude',a(3));
        rr=pitch.reference(t,ss);r.beta=r.beta+rr.beta;r.speed=r.speed+rr.speed;
    end
    return;
end
v=(t-s.reference_start)/s.reference_duration; q=min(max(v,0),1);
r.beta=s.reference_amplitude*(10*q^3-15*q^4+6*q^5);
r.speed=s.reference_amplitude/s.reference_duration*(30*q^2-60*q^3+30*q^4);
if v<=0||v>=1, r.speed=0; end
end
