/*
 * controller_sil.c (Strict ANSI C89/C90 compatible for LCC-win64 & embedded C compilers)
 * Complete 1 ms control task:
 *   1) Output-side angular-momentum-difference branch torque reconstruction
 *   2) Common-momentum ESO + ADRC + reference-trajectory rate-reduction governor
 *   3) 11-state nominal elastic-transmission 30 ms terminal prediction (precomputed matrices)
 *   4) Allocation-free closed-form KKT solver for strictly convex 3-var box+sum QP
 */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <windows.h>

typedef struct {
    double p_poles;
    double J[3], b[3], N[3], k[3], c[3], psi[3], Ld[3], Lq[3], Kt[3], Imax[3];
    double Jbeta, bbeta, Jeq, scale;
    double dt;
    double obs_bw, common_wo, common_wc, pos_gain;
    double gov_gain, gov_rec, gov_accel, max_rate;
    double slew[3];
    double ws, wt, wv, wd, vel_scale;
    double use_prediction; /* double for exact 8-byte alignment with MATLAB fread/fwrite */
    double CtAd[3][11];
    double CtEd[3];
    double CvAd[3][11];
    double CvEd[3];
    double Bt[3][3];
    double Bv[3][3];
    double obs_a;
    double obs_gain;
} CtrlParams;

typedef struct {
    int initialized;
    double obs_p[3], obs_f[3], obs_tau[3];
    double z1, z2;
    double prev_U[3];
    double authority, beta_g, vg;
} CtrlState;

static double clamp_val(double x, double lo, double hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

static void project_box_sum(const double target[3], const double lo[3], const double hi[3], double total, double out[3]) {
    int i, iter;
    double sum_lo = lo[0] + lo[1] + lo[2];
    double sum_hi = hi[0] + hi[1] + hi[2];
    double tol = 1e-10 * (1.0 + fabs(lo[0]) + fabs(lo[1]) + fabs(lo[2]) + fabs(hi[0]) + fabs(hi[1]) + fabs(hi[2]));
    double left, right, mid, x0, x1, x2;
    if (fabs(total - sum_lo) < tol) { out[0]=lo[0]; out[1]=lo[1]; out[2]=lo[2]; return; }
    if (fabs(total - sum_hi) < tol) { out[0]=hi[0]; out[1]=hi[1]; out[2]=hi[2]; return; }
    left = target[0] - hi[0]; right = target[0] - lo[0];
    for (i = 1; i < 3; ++i) {
        if (target[i] - hi[i] < left)  left  = target[i] - hi[i];
        if (target[i] - lo[i] > right) right = target[i] - lo[i];
    }
    left -= 1.0; right += 1.0;
    for (iter = 0; iter < 100; ++iter) {
        mid = 0.5 * (left + right);
        x0 = clamp_val(target[0] - mid, lo[0], hi[0]);
        x1 = clamp_val(target[1] - mid, lo[1], hi[1]);
        x2 = clamp_val(target[2] - mid, lo[2], hi[2]);
        if (x0 + x1 + x2 > total) left = mid; else right = mid;
    }
    mid = 0.5 * (left + right);
    out[0] = clamp_val(target[0] - mid, lo[0], hi[0]);
    out[1] = clamp_val(target[1] - mid, lo[1], hi[1]);
    out[2] = clamp_val(target[2] - mid, lo[2], hi[2]);
}

static double eval_quad3(double h11, double h12, double h13, double h22, double h23, double h33,
                         double g1, double g2, double g3, double x1, double x2, double x3) {
    return 0.5 * (x1*(h11*x1 + h12*x2 + h13*x3) +
                  x2*(h12*x1 + h22*x2 + h23*x3) +
                  x3*(h13*x1 + h23*x2 + h33*x3)) + g1*x1 + g2*x2 + g3*x3;
}

static int solve_box_qp_analytic_c(const double H[3][3], const double g[3],
                                   const double lo[3], const double hi[3],
                                   double total, double x_out[3]) {
    double h11 = H[0][0], h12 = H[0][1], h13 = H[0][2];
    double h22 = H[1][1], h23 = H[1][2], h33 = H[2][2];
    double g1 = g[0], g2 = g[1], g3 = g[2];
    double l1 = lo[0], l2 = lo[1], l3 = lo[2];
    double u1 = hi[0], u2 = hi[1], u3 = hi[2];
    double tol_b = 1e-9, tol_s = 1e-8;
    double a11, a22, a12, b1, b2, det, x1, x2, x3;
    double best = 1e300, bx1 = 0.0, bx2 = 0.0, bx3 = 0.0;
    double d23, d13, d12, fx, s, e, val;
    int found = 0, i, j, k;

    /* Fast path: interior optimum (3 free variables) */
    a11 = h11 - 2.0*h13 + h33;
    a22 = h22 - 2.0*h23 + h33;
    a12 = h12 - h13 - h23 + h33;
    b1  = (h13 - h33)*total + g1 - g3;
    b2  = (h23 - h33)*total + g2 - g3;
    det = a11*a22 - a12*a12;
    if (det > 1e-18) {
        x1 = (-a22*b1 + a12*b2) / det;
        x2 = ( a12*b1 - a11*b2) / det;
        x3 = total - x1 - x2;
        if (x1 >= l1 - tol_b && x1 <= u1 + tol_b &&
            x2 >= l2 - tol_b && x2 <= u2 + tol_b &&
            x3 >= l3 - tol_b && x3 <= u3 + tol_b) {
            x_out[0] = x1; x_out[1] = x2; x_out[2] = x3;
            return 1;
        }
    }

    /* 1 fixed variable (6 faces) */
    d23 = h22 - 2.0*h23 + h33;
    if (d23 > 1e-18) {
        for (k = 0; k < 2; ++k) {
            fx = (k == 0) ? l1 : u1; s = total - fx;
            e = g2 - g3 + (h12 - h13)*fx + (h23 - h33)*s;
            x2 = -e / d23; x3 = s - x2;
            if (x2 >= l2 - tol_b && x2 <= u2 + tol_b && x3 >= l3 - tol_b && x3 <= u3 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,fx,x2,x3);
                if (val < best) { best = val; bx1 = fx; bx2 = x2; bx3 = x3; found = 1; }
            }
        }
    }
    d13 = h11 - 2.0*h13 + h33;
    if (d13 > 1e-18) {
        for (k = 0; k < 2; ++k) {
            fx = (k == 0) ? l2 : u2; s = total - fx;
            e = g1 - g3 + (h12 - h23)*fx + (h13 - h33)*s;
            x1 = -e / d13; x3 = s - x1;
            if (x1 >= l1 - tol_b && x1 <= u1 + tol_b && x3 >= l3 - tol_b && x3 <= u3 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,fx,x3);
                if (val < best) { best = val; bx1 = x1; bx2 = fx; bx3 = x3; found = 1; }
            }
        }
    }
    d12 = h11 - 2.0*h12 + h22;
    if (d12 > 1e-18) {
        for (k = 0; k < 2; ++k) {
            fx = (k == 0) ? l3 : u3; s = total - fx;
            e = g1 - g2 + (h13 - h23)*fx + (h12 - h22)*s;
            x1 = -e / d12; x2 = s - x1;
            if (x1 >= l1 - tol_b && x1 <= u1 + tol_b && x2 >= l2 - tol_b && x2 <= u2 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,x2,fx);
                if (val < best) { best = val; bx1 = x1; bx2 = x2; bx3 = fx; found = 1; }
            }
        }
    }

    /* 2 fixed variables (12 edges) */
    for (i = 0; i < 2; ++i) {
        x1 = (i == 0) ? l1 : u1;
        for (j = 0; j < 2; ++j) {
            x2 = (j == 0) ? l2 : u2; x3 = total - x1 - x2;
            if (x3 >= l3 - tol_b && x3 <= u3 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,x2,x3);
                if (val < best) { best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = 1; }
            }
        }
    }
    for (i = 0; i < 2; ++i) {
        x1 = (i == 0) ? l1 : u1;
        for (j = 0; j < 2; ++j) {
            x3 = (j == 0) ? l3 : u3; x2 = total - x1 - x3;
            if (x2 >= l2 - tol_b && x2 <= u2 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,x2,x3);
                if (val < best) { best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = 1; }
            }
        }
    }
    for (i = 0; i < 2; ++i) {
        x2 = (i == 0) ? l2 : u2;
        for (j = 0; j < 2; ++j) {
            x3 = (j == 0) ? l3 : u3; x1 = total - x2 - x3;
            if (x1 >= l1 - tol_b && x1 <= u1 + tol_b) {
                val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,x2,x3);
                if (val < best) { best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = 1; }
            }
        }
    }

    /* 0 free variables (8 vertices fallback) */
    if (!found) {
        for (i = 0; i < 2; ++i) {
            x1 = (i == 0) ? l1 : u1;
            for (j = 0; j < 2; ++j) {
                x2 = (j == 0) ? l2 : u2;
                for (k = 0; k < 2; ++k) {
                    x3 = (k == 0) ? l3 : u3;
                    if (fabs(x1 + x2 + x3 - total) <= tol_s) {
                        val = eval_quad3(h11,h12,h13,h22,h23,h33,g1,g2,g3,x1,x2,x3);
                        if (val < best) { best = val; bx1 = x1; bx2 = x2; bx3 = x3; found = 1; }
                    }
                }
            }
        }
    }
    if (!found) return 0;
    x_out[0] = bx1; x_out[1] = bx2; x_out[2] = bx3;
    return 1;
}

static void controller_step_c(const double y_meas[14], double ref_beta, double ref_speed,
                              const double reported[3], const CtrlParams *P, CtrlState *S,
                              double iq_out[3], double U_out[3]) {
    double theta[3], omega[3], id[3], iq[3], beta, beta_dot;
    double v_num, Ua[3], Ua_sum, friction, v, Te;
    double p_mom[3], f_drv[3], one_m_a;
    double innov, vg_t, vg_new, beta_g0, accel, vref, request;
    double lo[3], hi[3], cap_hi[3], cap_lo[3], ch, li, ui, cl, total;
    double dir_sum, dir[3], rho[3];
    double invS, H[3][3], g[3], diag_base;
    double x0[11], Mhat, at[3], av[3], st, sv;
    double T[3][3], a_vec[3], Q[3][3], b_vec[3];
    double at_sum, av_mean, sc_vs, inv_vs, bt_sum, bv_mean, ht, hv;
    double lo_n[3], hi_n[3], tot_n, pu[3], ff[3], Ui, denom, alpha, vi;
    int i, j;

    theta[0] = y_meas[0]; theta[1] = y_meas[4]; theta[2] = y_meas[8];
    omega[0] = y_meas[1]; omega[1] = y_meas[5]; omega[2] = y_meas[9];
    id[0]    = y_meas[2]; id[1]    = y_meas[6]; id[2]    = y_meas[10];
    iq[0]    = y_meas[3]; iq[1]    = y_meas[7]; iq[2]    = y_meas[11];
    beta     = y_meas[12];
    beta_dot = y_meas[13];

    v_num = P->Jbeta * beta_dot;
    Ua_sum = 0.0;
    friction = P->bbeta * beta_dot;
    for (i = 0; i < 3; ++i) {
        v_num += P->J[i] * P->N[i] * omega[i];
        Te = 1.5 * P->p_poles * (P->psi[i] * iq[i] + (P->Ld[i] - P->Lq[i]) * id[i] * iq[i]);
        Ua[i] = P->N[i] * Te;
        Ua_sum += Ua[i];
        friction += P->b[i] * P->N[i] * omega[i];
        p_mom[i] = P->J[i] * P->N[i] * omega[i];
        f_drv[i] = Ua[i] - P->b[i] * P->N[i] * omega[i];
    }
    v = v_num / P->Jeq;

    /* 1. Momentum-difference branch torque observer */
    if (!S->initialized) {
        for (i = 0; i < 3; ++i) {
            S->obs_p[i] = p_mom[i];
            S->obs_f[i] = f_drv[i];
            S->obs_tau[i] = P->k[i] * (theta[i] / P->N[i] - beta) + P->c[i] * (omega[i] / P->N[i] - beta_dot);
            S->prev_U[i] = 0.0;
        }
        S->z1 = v; S->z2 = 0.0;
        S->authority = 1.0; S->beta_g = beta; S->vg = 0.0;
        S->initialized = 1;
    } else {
        one_m_a = 1.0 - P->obs_a;
        for (i = 0; i < 3; ++i) {
            S->obs_tau[i] = P->obs_a * S->obs_tau[i] + one_m_a * 0.5 * (f_drv[i] + S->obs_f[i])
                            - P->obs_gain * (p_mom[i] - S->obs_p[i]);
            S->obs_p[i] = p_mom[i];
            S->obs_f[i] = f_drv[i];
        }
    }

    /* 2. Common-momentum ESO + Reference Governor + ADRC */
    innov = v - S->z1;
    S->z1 += P->dt * (S->z2 + (Ua_sum - friction) / P->Jeq + 2.0 * P->common_wo * innov);
    S->z2 += P->dt * (P->common_wo * P->common_wo) * innov;

    vg_t = S->authority * clamp_val(ref_speed + P->gov_gain * (ref_beta - S->beta_g), -P->max_rate, P->max_rate);
    vg_new = S->vg + clamp_val(vg_t - S->vg, -P->gov_accel * P->dt, P->gov_accel * P->dt);
    beta_g0 = S->beta_g;
    S->beta_g = beta_g0 + P->dt * vg_new + P->dt * P->gov_gain * (1.0 - S->authority) * (beta - beta_g0);
    accel = (vg_new - S->vg) / P->dt;
    S->vg = vg_new;
    vref = clamp_val(vg_new + P->pos_gain * (S->beta_g - beta), -P->max_rate, P->max_rate);
    request = P->Jeq * (accel + P->common_wc * (vref - S->z1) - S->z2) + friction;

    /* 3. Feasible set */
    for (i = 0; i < 3; ++i) {
        ch = P->N[i] * P->Kt[i] * reported[i];
        cap_hi[i] = ch; cap_lo[i] = -ch;
        li = (cap_lo[i] > S->prev_U[i] - P->slew[i]*P->dt) ? cap_lo[i] : (S->prev_U[i] - P->slew[i]*P->dt);
        ui = (cap_hi[i] < S->prev_U[i] + P->slew[i]*P->dt) ? cap_hi[i] : (S->prev_U[i] + P->slew[i]*P->dt);
        if (li > ui) {
            cl = clamp_val(S->prev_U[i], cap_lo[i], cap_hi[i]);
            li = cl; ui = cl;
        }
        lo[i] = li; hi[i] = ui;
    }
    total = clamp_val(request, lo[0]+lo[1]+lo[2], hi[0]+hi[1]+hi[2]);
    dir_sum = 0.0;
    for (i = 0; i < 3; ++i) {
        dir[i] = (request < 0.0) ? ((-cap_lo[i] > 0.0) ? -cap_lo[i] : 0.0)
                                 : (( cap_hi[i] > 0.0) ?  cap_hi[i] : 0.0);
        dir_sum += dir[i];
    }
    for (i = 0; i < 3; ++i) rho[i] = (dir_sum > 0.0) ? (dir[i] / dir_sum) : 0.0;

    /* 4. 30 ms Elastic Prediction & QP Assembly */
    invS = 1.0 / P->scale;
    diag_base = P->ws + P->wd;
    for (i = 0; i < 3; ++i) {
        for (j = 0; j < 3; ++j) H[i][j] = (i == j) ? diag_base : 0.0;
        g[i] = -P->ws * rho[i] * total * invS - P->wd * S->prev_U[i] * invS;
    }

    if (P->use_prediction > 0.5) {
        for (i = 0; i < 3; ++i) {
            vi = omega[i] / P->N[i];
            x0[i]   = beta + (S->obs_tau[i] - P->c[i] * (vi - beta_dot)) / P->k[i];
            x0[4+i] = vi;
            x0[8+i] = Ua[i];
        }
        x0[3] = beta; x0[7] = beta_dot;
        Mhat = -P->Jeq * S->z2;

        for (i = 0; i < 3; ++i) {
            st = P->CtEd[i] * Mhat;
            sv = P->CvEd[i] * Mhat;
            for (j = 0; j < 11; ++j) {
                st += P->CtAd[i][j] * x0[j];
                sv += P->CvAd[i][j] * x0[j];
            }
            at[i] = st; av[i] = sv;
        }

        at_sum = at[0] + at[1] + at[2];
        av_mean = (av[0] + av[1] + av[2]) / 3.0;
        sc_vs = P->scale / P->vel_scale;
        inv_vs = 1.0 / P->vel_scale;
        for (i = 0; i < 3; ++i) {
            a_vec[i] = (at[i] - rho[i] * at_sum) * invS;
            b_vec[i] = (av[i] - av_mean) * inv_vs;
        }
        for (j = 0; j < 3; ++j) {
            bt_sum = P->Bt[0][j] + P->Bt[1][j] + P->Bt[2][j];
            bv_mean = (P->Bv[0][j] + P->Bv[1][j] + P->Bv[2][j]) / 3.0;
            for (i = 0; i < 3; ++i) {
                T[i][j] = P->Bt[i][j] - rho[i] * bt_sum;
                Q[i][j] = (P->Bv[i][j] - bv_mean) * sc_vs;
            }
        }
        for (i = 0; i < 3; ++i) {
            for (j = 0; j < 3; ++j) {
                ht = T[0][i]*T[0][j] + T[1][i]*T[1][j] + T[2][i]*T[2][j];
                hv = Q[0][i]*Q[0][j] + Q[1][i]*Q[1][j] + Q[2][i]*Q[2][j];
                H[i][j] += P->wt * ht + P->wv * hv;
            }
            g[i] += P->wt * (T[0][i]*a_vec[0] + T[1][i]*a_vec[1] + T[2][i]*a_vec[2])
                  + P->wv * (Q[0][i]*b_vec[0] + Q[1][i]*b_vec[1] + Q[2][i]*b_vec[2]);
        }
        H[0][1] = H[1][0] = 0.5*(H[0][1] + H[1][0]);
        H[0][2] = H[2][0] = 0.5*(H[0][2] + H[2][0]);
        H[1][2] = H[2][1] = 0.5*(H[1][2] + H[2][1]);
    }

    lo_n[0] = lo[0]*invS; lo_n[1] = lo[1]*invS; lo_n[2] = lo[2]*invS;
    hi_n[0] = hi[0]*invS; hi_n[1] = hi[1]*invS; hi_n[2] = hi[2]*invS;
    tot_n = total * invS;
    if (!solve_box_qp_analytic_c(H, g, lo_n, hi_n, tot_n, pu)) {
        ff[0] = rho[0]*tot_n; ff[1] = rho[1]*tot_n; ff[2] = rho[2]*tot_n;
        project_box_sum(ff, lo_n, hi_n, tot_n, pu);
    }

    for (i = 0; i < 3; ++i) {
        Ui = pu[i] * P->scale;
        U_out[i] = Ui;
        S->prev_U[i] = Ui;
        iq_out[i] = Ui / (P->N[i] * P->Kt[i]);
    }
    denom = (fabs(request) > 100.0) ? fabs(request) : 100.0;
    alpha = 1.0 - fabs(request - total) / denom;
    if (alpha < 0.0) alpha = 0.0;
    S->authority += (P->dt / P->gov_rec) * (alpha - S->authority);
}

static void heapsort_double(double *a, size_t n) {
    size_t start, end, root, child, swap_i;
    double tmp;
    if (n < 2) return;
    start = n / 2;
    while (start > 0) {
        start--;
        root = start;
        while (2 * root + 1 < n) {
            child = 2 * root + 1;
            swap_i = root;
            if (a[swap_i] < a[child]) swap_i = child;
            if (child + 1 < n && a[swap_i] < a[child + 1]) swap_i = child + 1;
            if (swap_i == root) break;
            tmp = a[root]; a[root] = a[swap_i]; a[swap_i] = tmp;
            root = swap_i;
        }
    }
    end = n - 1;
    while (end > 0) {
        tmp = a[end]; a[end] = a[0]; a[0] = tmp;
        root = 0;
        while (2 * root + 1 < end) {
            child = 2 * root + 1;
            swap_i = root;
            if (a[swap_i] < a[child]) swap_i = child;
            if (child + 1 < end && a[swap_i] < a[child + 1]) swap_i = child + 1;
            if (swap_i == root) break;
            tmp = a[root]; a[root] = a[swap_i]; a[swap_i] = tmp;
            root = swap_i;
        }
        end--;
    }
}

int main(int argc, char **argv) {
    CtrlParams P;
    FILE *fp, *fi, *fo;
    int n_traj = 0, n_steps = 0, n_rep = 5, tr, k, r, over_1ms = 0;
    size_t total_steps, idx, id2, i;
    double *inbuf, *outbuf, *times_us;
    LARGE_INTEGER freq, t0, t1;
    double to_us, batch_mean_us, sum_us = 0.0, p50, p95, p99, p999, tmax;
    volatile double sink = 0.0;
    CtrlState Sw, S;
    double iq_w[3], U_w[3], iq_t[3], U_t[3];
    const double *rec;
    double *ores;

    if (argc < 4) {
        fprintf(stderr, "Usage: %s <params.bin> <inputs.bin> <outputs.bin> [repeat_bench]\n", argv[0]);
        return 1;
    }
    fp = fopen(argv[1], "rb");
    if (!fp) { perror("open params"); return 2; }
    if (fread(&P, sizeof(CtrlParams), 1, fp) != 1) { perror("read params"); fclose(fp); return 3; }
    fclose(fp);

    fi = fopen(argv[2], "rb");
    if (!fi) { perror("open inputs"); return 4; }
    fread(&n_traj, sizeof(int), 1, fi);
    fread(&n_steps, sizeof(int), 1, fi);
    total_steps = (size_t)n_traj * (size_t)n_steps;
    inbuf = (double *)malloc(total_steps * 19 * sizeof(double));
    outbuf = (double *)malloc(total_steps * 6 * sizeof(double));
    times_us = (double *)malloc(total_steps * sizeof(double));
    if (!inbuf || !outbuf || !times_us) { fprintf(stderr, "OOM\n"); return 5; }
    if (fread(inbuf, sizeof(double), total_steps * 19, fi) != total_steps * 19) {
        fprintf(stderr, "short read inputs\n"); return 6;
    }
    fclose(fi);

    QueryPerformanceFrequency(&freq);
    to_us = 1e6 / (double)freq.QuadPart;

    /* Warmup 200 steps (untimed) */
    memset(&Sw, 0, sizeof(Sw));
    for (k = 0; k < 200 && k < n_steps; ++k) {
        rec = inbuf + (size_t)k * 19;
        controller_step_c(rec, rec[14], rec[15], rec + 16, &P, &Sw, iq_w, U_w);
    }

    /* Timed per-step SIL pass across all trajectories */
    idx = 0;
    for (tr = 0; tr < n_traj; ++tr) {
        memset(&S, 0, sizeof(S));
        for (k = 0; k < n_steps; ++k) {
            rec = inbuf + idx * 19;
            ores = outbuf + idx * 6;
            QueryPerformanceCounter(&t0);
            controller_step_c(rec, rec[14], rec[15], rec + 16, &P, &S, ores, ores + 3);
            QueryPerformanceCounter(&t1);
            times_us[idx] = (double)(t1.QuadPart - t0.QuadPart) * to_us;
            idx++;
        }
    }

    /* Tightly batched benchmark to eliminate per-call QPC timer overhead */
    if (argc >= 5) n_rep = atoi(argv[4]);
    if (n_rep < 1) n_rep = 1;
    QueryPerformanceCounter(&t0);
    for (r = 0; r < n_rep; ++r) {
        id2 = 0;
        for (tr = 0; tr < n_traj; ++tr) {
            memset(&S, 0, sizeof(S));
            for (k = 0; k < n_steps; ++k) {
                rec = inbuf + id2 * 19;
                controller_step_c(rec, rec[14], rec[15], rec + 16, &P, &S, iq_t, U_t);
                sink += iq_t[0];
                id2++;
            }
        }
    }
    QueryPerformanceCounter(&t1);
    batch_mean_us = ((double)(t1.QuadPart - t0.QuadPart) * to_us) / ((double)n_rep * (double)total_steps);

    fo = fopen(argv[3], "wb");
    if (!fo) { perror("open outputs"); return 7; }
    fwrite(outbuf, sizeof(double), total_steps * 6, fo);
    fclose(fo);

    for (i = 0; i < total_steps; ++i) {
        sum_us += times_us[i];
        if (times_us[i] > 1000.0) over_1ms++;
    }
    heapsort_double(times_us, total_steps);
    p50  = times_us[(size_t)(0.50  * (double)(total_steps - 1))];
    p95  = times_us[(size_t)(0.95  * (double)(total_steps - 1))];
    p99  = times_us[(size_t)(0.99  * (double)(total_steps - 1))];
    p999 = times_us[(size_t)(0.999 * (double)(total_steps - 1))];
    tmax = times_us[total_steps - 1];

    printf("SIL_C_BENCH: mode=%s traj=%d steps=%d batch_mean_us=%.4f per_step_mean_us=%.4f p50_us=%.4f p95_us=%.4f p99_us=%.4f p999_us=%.4f max_us=%.4f over_1ms=%d sink=%.3e\n",
           (P.use_prediction > 0.5) ? "dynamic" : "static", n_traj, (int)total_steps,
           batch_mean_us, sum_us / (double)total_steps, p50, p95, p99, p999, tmax, over_1ms, (double)sink);

    free(inbuf); free(outbuf); free(times_us);
    return 0;
}
