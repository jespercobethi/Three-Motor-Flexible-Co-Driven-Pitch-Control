function [x, info] = solve_box_qp_analytic(H, g, lo, hi, total)
%SOLVE_BOX_QP_ANALYTIC Allocation-free exact closed-form KKT / active-face solver
% for 3-variable strictly convex box+sum-equality QP:
%   min 0.5*x'*H*x + g'*x   s.t. ones'*x = total, lo <= x <= hi.
% Mathematically identical to 27-face enumeration with deterministic O(1) scalar FLOPs.

h11 = H(1,1); h12 = H(1,2); h13 = H(1,3);
h22 = H(2,2); h23 = H(2,3); h33 = H(3,3);
g1 = g(1); g2 = g(2); g3 = g(3);
l1 = lo(1); l2 = lo(2); l3 = lo(3);
u1 = hi(1); u2 = hi(2); u3 = hi(3);
tol_b = 1e-9;
tol_s = 1e-8;

% Fast-path 1: 3 free variables (strictly convex interior optimum -> global unique solution!)
a11 = h11 - 2*h13 + h33;
a22 = h22 - 2*h23 + h33;
a12 = h12 - h13 - h23 + h33;
b1  = (h13 - h33)*total + g1 - g3;
b2  = (h23 - h33)*total + g2 - g3;
detA = a11*a22 - a12*a12;
if detA > 1e-18
    x1 = (-a22*b1 + a12*b2) / detA;
    x2 = ( a12*b1 - a11*b2) / detA;
    x3 = total - x1 - x2;
    if x1 >= l1 - tol_b && x1 <= u1 + tol_b && ...
       x2 >= l2 - tol_b && x2 <= u2 + tol_b && ...
       x3 >= l3 - tol_b && x3 <= u3 + tol_b
        x = [x1; x2; x3];
        val = 0.5*(x1*(h11*x1 + h12*x2 + h13*x3) + x2*(h12*x1 + h22*x2 + h23*x3) + x3*(h13*x1 + h23*x2 + h33*x3)) ...
            + g1*x1 + g2*x2 + g3*x3;
        info = struct('status','optimal_interior_closed_form','objective',val,'active',[0;0;0], ...
            'sum_residual',abs(x1+x2+x3-total),'bound_violation',max([0; l1-x1; l2-x2; l3-x3; x1-u1; x2-u2; x3-u3]));
        return;
    end
end

best = inf;
bx1 = 0; bx2 = 0; bx3 = 0;
found = false;

% Case 2: 1 fixed variable (2 free -> closed-form scalar quadratic minimum), 6 faces
% 2a) fix x1 in {l1, u1}, free (x2, x3), x3 = s - x2
d23 = h22 - 2*h23 + h33;
if d23 > 1e-18
    for k = 1:2
        if k == 1, fx = l1; else, fx = u1; end
        s = total - fx;
        e = g2 - g3 + (h12 - h13)*fx + (h23 - h33)*s;
        x2 = -e / d23;
        x3 = s - x2;
        if x2 >= l2 - tol_b && x2 <= u2 + tol_b && x3 >= l3 - tol_b && x3 <= u3 + tol_b
            val = 0.5*(fx*(h11*fx + h12*x2 + h13*x3) + x2*(h12*fx + h22*x2 + h23*x3) + x3*(h13*fx + h23*x2 + h33*x3)) ...
                + g1*fx + g2*x2 + g3*x3;
            if val < best, best = val; bx1 = fx; bx2 = x2; bx3 = x3; found = true; end
        end
    end
end

% 2b) fix x2 in {l2, u2}, free (x1, x3), x3 = s - x1
d13 = h11 - 2*h13 + h33;
if d13 > 1e-18
    for k = 1:2
        if k == 1, fx = l2; else, fx = u2; end
        s = total - fx;
        e = g1 - g3 + (h12 - h23)*fx + (h13 - h33)*s;
        x1 = -e / d13;
        x3 = s - x1;
        if x1 >= l1 - tol_b && x1 <= u1 + tol_b && x3 >= l3 - tol_b && x3 <= u3 + tol_b
            val = 0.5*(x1*(h11*x1 + h12*fx + h13*x3) + fx*(h12*x1 + h22*fx + h23*x3) + x3*(h13*x1 + h23*fx + h33*x3)) ...
                + g1*x1 + g2*fx + g3*x3;
            if val < best, best = val; bx1 = x1; bx2 = fx; bx3 = x3; found = true; end
        end
    end
end

% 2c) fix x3 in {l3, u3}, free (x1, x2), x2 = s - x1
d12 = h11 - 2*h12 + h22;
if d12 > 1e-18
    for k = 1:2
        if k == 1, fx = l3; else, fx = u3; end
        s = total - fx;
        e = g1 - g2 + (h13 - h23)*fx + (h12 - h22)*s;
        x1 = -e / d12;
        x2 = s - x1;
        if x1 >= l1 - tol_b && x1 <= u1 + tol_b && x2 >= l2 - tol_b && x2 <= u2 + tol_b
            val = 0.5*(x1*(h11*x1 + h12*x2 + h13*fx) + x2*(h12*x1 + h22*x2 + h23*fx) + fx*(h13*x1 + h23*x2 + h33*fx)) ...
                + g1*x1 + g2*x2 + g3*fx;
            if val < best, best = val; bx1 = x1; bx2 = x2; bx3 = fx; found = true; end
        end
    end
end

% Case 3: 2 fixed variables (1 free -> direct subtraction), 12 edges
% 3a) free x3
for i = 1:2
    if i == 1, x1 = l1; else, x1 = u1; end
    for j = 1:2
        if j == 1, x2 = l2; else, x2 = u2; end
        x3 = total - x1 - x2;
        if x3 >= l3 - tol_b && x3 <= u3 + tol_b
            val = 0.5*(x1*(h11*x1 + h12*x2 + h13*x3) + x2*(h12*x1 + h22*x2 + h23*x3) + x3*(h13*x1 + h23*x2 + h33*x3)) ...
                + g1*x1 + g2*x2 + g3*x3;
            if val < best, best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = true; end
        end
    end
end
% 3b) free x2
for i = 1:2
    if i == 1, x1 = l1; else, x1 = u1; end
    for j = 1:2
        if j == 1, x3 = l3; else, x3 = u3; end
        x2 = total - x1 - x3;
        if x2 >= l2 - tol_b && x2 <= u2 + tol_b
            val = 0.5*(x1*(h11*x1 + h12*x2 + h13*x3) + x2*(h12*x1 + h22*x2 + h23*x3) + x3*(h13*x1 + h23*x2 + h33*x3)) ...
                + g1*x1 + g2*x2 + g3*x3;
            if val < best, best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = true; end
        end
    end
end
% 3c) free x1
for i = 1:2
    if i == 1, x2 = l2; else, x2 = u2; end
    for j = 1:2
        if j == 1, x3 = l3; else, x3 = u3; end
        x1 = total - x2 - x3;
        if x1 >= l1 - tol_b && x1 <= u1 + tol_b
            val = 0.5*(x1*(h11*x1 + h12*x2 + h13*x3) + x2*(h12*x1 + h22*x2 + h23*x3) + x3*(h13*x1 + h23*x2 + h33*x3)) ...
                + g1*x1 + g2*x2 + g3*x3;
            if val < best, best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = true; end
        end
    end
end

% Case 4: 0 free variables (8 box vertices, fallback when box sum is tight)
if ~found
    for i = 1:2
        if i == 1, x1 = l1; else, x1 = u1; end
        for j = 1:2
            if j == 1, x2 = l2; else, x2 = u2; end
            for k = 1:2
                if k == 1, x3 = l3; else, x3 = u3; end
                if abs(x1 + x2 + x3 - total) <= tol_s
                    val = 0.5*(x1*(h11*x1 + h12*x2 + h13*x3) + x2*(h12*x1 + h22*x2 + h23*x3) + x3*(h13*x1 + h23*x2 + h33*x3)) ...
                        + g1*x1 + g2*x2 + g3*x3;
                    if val < best, best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = true; end
                end
            end
        end
    end
end

assert(found, 'rev:noSolution', 'No feasible active face found in analytic QP');
x = [bx1; bx2; bx3];
info = struct('status','optimal_closed_form_active','objective',best,'active',[], ...
    'sum_residual',abs(bx1+bx2+bx3-total), ...
    'bound_violation',max([0; l1-bx1; l2-bx2; l3-bx3; bx1-u1; bx2-u2; bx3-u3]));
end
