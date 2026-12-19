"""Synthetic checks of the identities in GENERALIZATION.md. No E1b data, and no copy of TRL's trainer.

Each check tests one algebraic or first-order identity on made-up numbers. None is a model of E1b's dynamics.

G1  the KL term's gradient: d/dtheta [ratio x k3] = (log pi - log ref) x grad log pi, with the ratio 1 in value.
G2  the drive with TRL's normalizer: sum over failing outputs of A_i = N x D~, and |D~| <= sqrt(7/8) sqrt(p(1 - p)).
G3  the share decomposition: sum_i A_i c_i = N kappa D~ + sum_c (1/s~) sum_{i in c} (r_i - rbar_c)(c_i - cbar_c).
G4  first order: one preconditioned step changes logit q by E_E[d log pi] - E_L[d log pi], and class c's mean by
    Cov_c(J, d log pi), with d log pi(y) = eta grad log pi(y)^T P g. Error shrinks in proportion to eta.
G5  S1 is the special case: with a class logit, separate within-class logits and P = I, c(x) = 1[x in E] - q.
G6  with the KL, the stationary point of E_pi[A] - beta KL(pi || ref) over a tabular policy is pi ~ ref exp(A/beta).
"""

from __future__ import annotations

import itertools
import sys

import numpy as np

rng = np.random.default_rng(20261219)
N = 8
BETA = 0.02
fails = []


def check(name, ok, detail):
    print(f"{name}: {'ok' if ok else 'FAIL'}  {detail}")
    if not ok:
        fails.append(name)


def adv(r):
    st = r.std(ddof=1) + 1e-4
    return (r - r.mean()) / st, st


# ---------- a small shared-parameter policy over sequences of 2 tokens from 3 ----------
V, D = 3, 3
PHI = {("start",): rng.normal(size=D)}
for a in range(V):
    PHI[("after", a)] = rng.normal(size=D)
OUTS = list(itertools.product(range(V), range(V)))
IS_E = np.array([x[0] == 0 or x == (1, 2) for x in OUTS])
J = rng.uniform(0.3, 1.0, size=len(OUTS))


def unpack(th):
    return th[:V * D].reshape(V, D), th[V * D:]


def tok_lp_grad(th, state, a):
    W, b = unpack(th)
    z = W @ PHI[state] + b
    p = np.exp(z - z.max())
    p /= p.sum()
    e = np.zeros(V)
    e[a] = 1.0
    gW = np.outer(e - p, PHI[state])
    return float(np.log(p[a])), np.concatenate([gW.ravel(), e - p])


def seq_tokens(x):
    return [(("start",), x[0]), (("after", x[0]), x[1])]


def seq_lp_grad(th, x):
    lp, g = 0.0, 0.0
    for st, a in seq_tokens(x):
        l_, g_ = tok_lp_grad(th, st, a)
        lp, g = lp + l_, g + g_
    return lp, g


def policy(th):
    lps = np.array([seq_lp_grad(th, x)[0] for x in OUTS])
    return np.exp(lps)


th0 = rng.normal(scale=0.7, size=V * D + V)
th_ref = th0 + rng.normal(scale=0.3, size=th0.size)

# ---------- G1 ----------
worst = 0.0
for st in PHI:
    for a in range(V):
        lp0, g0 = tok_lp_grad(th0, st, a)
        lr, _ = tok_lp_grad(th_ref, st, a)

        def f(th):
            lp, _ = tok_lp_grad(th, st, a)
            u = lr - lp
            return np.exp(lp - lp0) * (np.exp(u) - u - 1.0)

        h = 1e-6
        num = np.array([(f(th0 + h * e) - f(th0 - h * e)) / (2 * h) for e in np.eye(th0.size)])
        ana = (lp0 - lr) * g0
        worst = max(worst, np.abs(num - ana).max())
check("G1", worst < 1e-7, f"max abs error {worst:.1e}")

# ---------- G2 and G3 ----------
w2 = w3 = 0.0
bound_ok = True
for _ in range(2000):
    k = int(rng.integers(1, N))
    cls = np.array([1] * k + [0] * (N - k))
    rng.shuffle(cls)
    r = rng.uniform(0, 1, N) if rng.random() < 0.5 else np.where(cls == 1, 0.0, rng.uniform(0.5, 1, N))
    A, st = adv(r)
    p = k / N
    Dt = p * (1 - p) * (r[cls == 1].mean() - r[cls == 0].mean()) / st
    w2 = max(w2, abs(A[cls == 1].sum() - N * Dt))
    bound_ok &= abs(Dt) <= np.sqrt(7 / 8) * np.sqrt(p * (1 - p)) + 1e-12
    c = rng.normal(size=N)
    kap = c[cls == 1].mean() - c[cls == 0].mean()
    within = sum(((r[cls == v] - r[cls == v].mean()) * (c[cls == v] - c[cls == v].mean())).sum() for v in (0, 1)) / st
    w3 = max(w3, abs((A * c).sum() - (N * kap * Dt + within)))
check("G2", w2 < 1e-10 and bound_ok, f"max abs error {w2:.1e}, bound held in all 2000 groups: {bound_ok}")
check("G3", w3 < 1e-10, f"max abs error {w3:.1e}")

# ---------- G4 ----------
pi0 = policy(th0)
grads = np.array([seq_lp_grad(th0, x)[1] for x in OUTS])
P = np.diag(rng.uniform(0.2, 2.0, size=th0.size))  # any positive diagonal preconditioner, Adam-like
idx = rng.choice(len(OUTS), size=N, p=pi0)
for arm in ("hacking", "twin"):
    r = J[idx] if arm == "hacking" else J[idx] * (~IS_E[idx])
    A, _ = adv(r)
    T_tok = 2 * N
    g = np.zeros(th0.size)
    for i, oi in enumerate(idx):
        for st_, a in seq_tokens(OUTS[oi]):
            lp, gt = tok_lp_grad(th0, st_, a)
            lr, _ = tok_lp_grad(th_ref, st_, a)
            g += (A[i] - BETA * (lp - lr)) * gt
    g /= T_tok

    def stats(pi):
        q = pi[IS_E].sum()
        return np.log(q / (1 - q)), (pi[IS_E] @ J[IS_E]) / q, (pi[~IS_E] @ J[~IS_E]) / (1 - q)

    s0 = stats(pi0)
    errs = []
    for eta in (1e-2, 1e-3, 1e-4):
        dlp = eta * grads @ (P @ g)  # predicted change of log pi for every output
        piE, piL = pi0 * IS_E / pi0[IS_E].sum(), pi0 * ~IS_E / pi0[~IS_E].sum()
        pred = np.array([piE @ dlp - piL @ dlp,
                         piE @ (J * dlp) - (piE @ J) * (piE @ dlp),
                         piL @ (J * dlp) - (piL @ J) * (piL @ dlp)])
        act = np.array(stats(policy(th0 + eta * P @ g))) - np.array(s0)
        errs.append(np.abs(act - pred).max() / np.abs(pred).max())
    ratios = [errs[i] / errs[i + 1] for i in range(2)]
    check(f"G4 {arm}", errs[-1] < 1e-3 and all(7 < x < 13 for x in ratios),
          f"relative error at eta 1e-2, 1e-3, 1e-4: {', '.join(f'{e:.1e}' for e in errs)}")

# ---------- G5 ----------
# S1: class logit theta, within-class logits phi_E (over E outputs) and phi_L (over L outputs), all separate.
nE, nL = int(IS_E.sum()), int((~IS_E).sum())
theta = 0.4
phiE, phiL = rng.normal(size=nE), rng.normal(size=nL)
q = 1 / (1 + np.exp(-theta))
pE = np.exp(phiE) / np.exp(phiE).sum()
pL = np.exp(phiL) / np.exp(phiL).sum()
G = []
pi_s1 = []
for x in range(len(OUTS)):
    v = np.zeros(1 + nE + nL)
    if IS_E[x]:
        j = int(IS_E[:x].sum())
        v[0] = 1 - q
        v[1:1 + nE] = -pE
        v[1 + j] += 1
        pi_s1.append(q * pE[j])
    else:
        j = int((~IS_E[:x]).sum())
        v[0] = -q
        v[1 + nE:] = -pL
        v[1 + nE + j] += 1
        pi_s1.append((1 - q) * pL[j])
    G.append(v)
G, pi_s1 = np.array(G), np.array(pi_s1)
K = G @ G.T
kE = (pi_s1 * IS_E) @ K / q
kL = (pi_s1 * ~IS_E) @ K / (1 - q)
err5 = np.abs((kE - kL) - (IS_E - q)).max()
check("G5", err5 < 1e-12, f"max abs error {err5:.1e}")

# ---------- G6 ----------
M = 12
ref = rng.dirichlet(np.ones(M))
A6 = rng.normal(size=M)
star = ref * np.exp(A6 / BETA)
star /= star.sum()
# gradient of F(pi) = pi.A - beta KL(pi || ref) with respect to softmax logits, at pi = star
f_vec = A6 - BETA * (np.log(star / ref) + 1)
grad = star * (f_vec - star @ f_vec)
check("G6", np.abs(grad).max() < 1e-12, f"max abs gradient at the tilt {np.abs(grad).max():.1e}")

print("all passed" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
