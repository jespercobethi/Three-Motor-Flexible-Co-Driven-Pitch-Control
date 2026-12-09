function P=defaults(P)
% Frozen S4B candidate v1. All mechanical values are nominal assumptions.
P.position_gain=2.4; P.common_wc=12; P.common_wo=30;
P.observer_bandwidth=60; P.prediction_horizon=.03; P.current_bandwidth=800;
P.share_weight=.03; P.torque_weight=8; P.velocity_weight=.05; P.move_weight=.05;
P.velocity_scale=.01; P.slew=3e6*ones(3,1);
P.governor_gain=8; P.governor_recovery=.08; P.governor_accel=.3;
P.use_capacity=true; P.use_prediction=true; P.use_movement=true; P.use_antiwindup=true;
P.force_fallback=false;
end
