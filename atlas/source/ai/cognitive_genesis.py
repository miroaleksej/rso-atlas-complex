"""Genesis mode of the existing Atlas neural organ.

No Atlas candidate ledger, scientific archive, weights or theory is loaded.
The state starts empty. Data-bound associative junctions and expression nodes
are born from observed sensor/response streams, and can transfer between worlds.
A finite execution tranche does not impose an ontology/grammar depth ceiling.

CAUTION: The numerical worlds used in evaluation are synthetic. Successful
prediction is not independent WORLD verification of a physical scientific law.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, islice, zip_longest
from hashlib import sha256
from fractions import Fraction
import json
import math
import os
import fcntl
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
from scipy import sparse

GENESIS_SCHEMA = 'atlas-neural-genesis/v1'
PRIMITIVES = ('square', 'sin', 'cos', 'tanh', 'abs', 'mul', 'add', 'sub')
# Legacy grammar above is retained byte-for-byte in meaning; scientific operation
# birth is delegated to Mathematical Invention from observed residuals.


def token(expr: tuple) -> str:
    return json.dumps(expr, ensure_ascii=False, separators=(',', ':'))


def _is_leaf(node: tuple) -> bool:
    return node[0] == 'axis'


def depth(expr: tuple) -> int:
    return 0 if _is_leaf(expr) else 1 + max(depth(c) for c in expr[1:] if isinstance(c, tuple))


def emit_programs(arity: int) -> Iterable[tuple]:
    """Fair depth-order enumeration, without any permanent formula depth cap."""
    seen: set[str] = set()
    level: list[tuple] = [('axis', i) for i in range(arity)]
    # Explicitly create one constant-free expression language from observed axes.
    d = 0
    while True:
        fresh = []
        for expr in level:
            key = token(expr)
            if key not in seen:
                seen.add(key)
                fresh.append(expr)
                yield expr
        if not fresh and d > 0:
            break
        pool = list(fresh)
        old = [json.loads(k) for k in sorted(seen)]
        # Use previously enumerated lower-order expressions. Large spaces are
        # generated lazily by the consumer's finite per-episode search budget.
        prior = [to_tuple(e) for e in old]
        nxt: list[tuple] = []
        for p in prior:
            for op in ('square', 'sin', 'cos', 'tanh', 'abs'):
                nxt.append((op, p))
        for a in prior:
            for b in prior:
                for op in ('mul', 'add', 'sub'):
                    if op in ('mul', 'add') and token(a) > token(b):
                        continue
                    nxt.append((op, a, b))
        level = [p for p in nxt if depth(p) == d + 1]
        d += 1


def to_tuple(x: Any) -> tuple:
    return tuple(to_tuple(c) if isinstance(c, list) else c for c in x)


def calc(expr: tuple, X: np.ndarray) -> np.ndarray:
    op = expr[0]
    if op == 'axis':
        return X[:, int(expr[1])]
    if op == 'square':
        v = calc(expr[1], X)
        return np.square(v)
    if op == 'sin': return np.sin(calc(expr[1], X))
    if op == 'cos': return np.cos(calc(expr[1], X))
    if op == 'tanh': return np.tanh(calc(expr[1], X))
    if op == 'abs': return np.abs(calc(expr[1], X))
    # Structural operator semantics, NOT preloaded physical laws. Each of these
    # can enter the candidate language only after Mathematical Invention has
    # proposed the corresponding operation signature from training residuals.
    if op == 'reciprocal':
        v = calc(expr[1], X)
        # Mathematical domain is v != 0, not |v| > an arbitrary epsilon.
        with np.errstate(over='ignore', divide='ignore', invalid='ignore'):
            return np.divide(1.0, v, out=np.full_like(v, np.nan, dtype=float), where=v != 0)
    if op == 'exp':
        v = calc(expr[1], X)
        with np.errstate(over='ignore', invalid='ignore'):
            return np.exp(v)
    if op == 'signed_log1p':
        v = calc(expr[1], X)
        return np.sign(v)*np.log1p(np.abs(v))
    if op == 'log_abs':
        v = np.abs(calc(expr[1], X))
        with np.errstate(divide='ignore', invalid='ignore'):
            return np.log(np.where(v != 0, v, np.nan))
    if op == 'real_power':
        v = np.asarray(calc(expr[1], X), dtype=float)
        # The exponent is the exact rational specified in the frozen program.
        # A decimal exponent is *not* silently reconstructed as, e.g., 1/3.
        try:
            exponent_q = Fraction(str(expr[2]))
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            raise ValueError('real_power requires a finite rational exponent') from exc
        exponent = float(exponent_q)
        if not math.isfinite(exponent):
            raise ValueError('real_power exponent must be finite')
        result = np.full(v.shape, np.nan, dtype=float)
        # Positive bases have an unambiguous real branch for any rational power.
        positive = v > 0
        with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
            np.power(v, exponent, out=result, where=positive)
            # A negative base has a real value only for odd denominators.
            if exponent_q.denominator % 2 == 1:
                negative = v < 0
                magnitude = np.power(np.abs(v), exponent, where=negative,
                                     out=np.full(v.shape, np.nan, dtype=float))
                result[negative] = magnitude[negative] * (-1 if exponent_q.numerator % 2 else 1)
            # 0**p is defined for p > 0; 0**0 and 0**negative are undefined.
            if exponent_q > 0:
                result[v == 0] = 0.0
        return result
    if op == 'hinge':
        v = calc(expr[1], X)
        return np.maximum(v-float(expr[2]), 0.0)
    a = calc(expr[1], X)
    b = calc(expr[2], X)
    if op == 'mul': return a * b
    if op == 'add': return a + b
    if op == 'sub': return a - b
    if op == 'divide':
        with np.errstate(over='ignore', divide='ignore', invalid='ignore'):
            return np.divide(a, b, out=np.full_like(a, np.nan, dtype=float), where=b != 0)
    raise ValueError('unknown operator: ' + str(op))



def born_mathematical_expressions(arity: int, language_receipt: Mapping[str, Any], *,
                                  search_epoch: int, budget: int) -> list[tuple]:
    """Executable *structures* from the existing FunctionLanguageBirth receipt.

    No scientific law/table/response is loaded. Every constructor has a simple
    mathematical meaning; the residual diagnosis licenses its use for this
    research tranche, not its truth. A finite dovetail explores composite syntax
    at increasing depths without a global depth or axis-count ceiling.
    """
    if budget <= 0 or not (language_receipt.get('generated_languages') or language_receipt.get('open_mathematical_operations')):
        return []
    # Bind symbols to signatures issued by Mathematical Invention rather than
    # importing an alternative Genesis-only catalogue of formula families.
    names = {str(op) for row in language_receipt.get('generated_languages', ())
             for op in row.get('operations', ())}
    # FAIR OPEN route. The earlier stage may miss a signal (e.g. an exponential
    # locally approximated by a polynomial). A diagnostic can PRIORITIZE, never
    # permanently forbid a generic mathematical operation already declared by
    # the existing Mathematical Invention owner.
    names.update(str(op) for op in language_receipt.get('open_mathematical_operations', ()))
    unary = tuple(sorted(names & {'reciprocal', 'exp', 'signed_log1p'}))
    if 'signed_log1p' in names: unary += ('log_abs',)  # derived logarithm domain branch
    binary = ('divide',) if 'reciprocal' in names else ()
    exponent_rows = [r for r in language_receipt['generated_languages']
                     if 'real_power' in r.get('operations', ())]
    exponents = []
    for r in exponent_rows:
        param = r.get('parameterized_operation', {})
        val = param.get('seed_exponent')
        if val is not None and math.isfinite(float(val)) and float(val)>0:
            exponents.append(float(val))
        # Dovetail refinements around learned exponents, never a fixed exponent
        # table or a hard maximum power in the ontology.
        if val is not None:
            step = 1.0/(search_epoch + 2)
            exponents.extend([max(0.0625, float(val)-step), float(val)+step])
    unary = unary + (('hinge',) if 'hinge' in names else ())
    axes = [('axis', i) for i in range(arity)]
    # Include existing legacy expressions as algebraic building blocks. Those
    # are not scientific facts; they are native generic mathematical syntax.
    bases = axes + [('square', a) for a in axes]
    for a in axes:
        for b in axes:
            if a != b: bases.append(('mul', a, b))
    def expand_once(seeds: list[tuple]):
        for a in seeds:
            for op in unary:
                if op == 'hinge':
                    yield ('hinge', a, 0.0)
                else:
                    yield (op, a)
            for power in exponents:
                yield ('real_power', a, power)
            for b in axes:
                for op in binary:
                    yield (op, a, b)
    # A progressively wider shell is explored each epoch. No pre-set depth
    # ceiling; newly born constructors can reach arbitrary finite composition.
    seen=set()
    frontier=bases
    produced=0
    traversed=0
    epoch_skip=search_epoch*budget
    shell_limit=search_epoch+3
    for shell in range(shell_limit):
        nxt=[]
        for item in expand_once(frontier):
            k=token(item)
            if k not in seen:
                seen.add(k);nxt.append(item)
                traversed+=1
                if traversed<=epoch_skip:continue
                yield item
                produced+=1
                if produced>=budget:return
        # Only execution resources are bounded; future epochs advance deeper.
        frontier=nxt[:max(6,budget*3)]
        if not frontier:return


def diagnose_genesis_operation_gap(X: np.ndarray, y: np.ndarray) -> dict[str, Any]:
    """Invoke the *existing* Mathematical Invention owner on observed residuals.

    Residual is cross-fitted on five deterministic observational folds. No
    selection/holdout responses are accepted here; caller owns that boundary.
    """
    from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
    n=len(y)
    if n<12:return {'status':'INSUFFICIENT_OBSERVATIONS', 'generated_languages':[]}
    # Fold-local affine null. The birth owner receives an honest out-of-fold
    # residual rather than fitted target or a preloaded law family label.
    folds=np.arange(n)%5
    A=np.column_stack((np.ones(n),X))
    residual=np.zeros(n, dtype=float)
    for i in range(5):
        train=folds!=i;valid=~train
        w=np.linalg.lstsq(A[train],y[train],rcond=None)[0]
        residual[valid]=y[valid]-A[valid]@w
    scale=max(float(np.std(y)),1e-12)
    return dict(FunctionLanguageBirthEngine().diagnose(
        coordinates=X.tolist(), residuals=residual.tolist(),
        baseline_nrmse=float(np.sqrt(np.mean(residual*residual))/scale),
        minimum_birth_nrmse=0.0, minimum_signal=0.12,
        maximum_languages=7))

def fingerprint(obj: Mapping[str, Any]) -> str:
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def model_fit(X: np.ndarray, y: np.ndarray, phi: np.ndarray, ridge: float = 0.001) -> np.ndarray:
    # All models have the same adjustable coefficient count. No access to test Y.
    Z = np.column_stack((np.ones(len(X)), X, phi))
    A = Z.T @ Z + ridge * np.eye(Z.shape[1]); A[0, 0] -= ridge
    return np.linalg.solve(A, Z.T @ y)


def model_predict(X: np.ndarray, phi: np.ndarray, w: np.ndarray) -> np.ndarray:
    return np.column_stack((np.ones(len(X)), X, phi)) @ w


# A research-local operator is induced from observations, not selected from the
# existing FunctionLanguageBirthEngine's named operation families.  It is a
# mathematical function on normalized continuous coordinates, NOT a new law.
def _interaction_columns(X: np.ndarray, axes: tuple[int, ...], bounds: list[list[float]],
                         order: int) -> tuple[np.ndarray, list[list[int]]]:
    """Generic k-ary tensor interaction; existing binary cases keep their semantics.

    Only genuinely joint products (positive degree on every selected axis)
    enter the interaction basis.  All affine/low-order main effects stay in the
    unchanged baseline.  The mathematical constructor does not encode physics.
    """
    from numpy.polynomial.chebyshev import chebvander
    if len(axes) < 1 or len(set(axes)) != len(axes) or order < max(2,len(axes)):
        raise ValueError('invalid born interaction arity/order')
    # Enumerate ONLY feasible positive-degree vectors (C(order,k) elements).
    # Lexicographic order is deliberately identical to the original binary
    # product/filter enumeration: old frozen coefficient vectors keep their
    # exact execution semantics across this upgrade.
    def feasible_degrees(prefix, remaining):
        slots=len(axes)-len(prefix)
        if not slots:
            if len(axes)>1 or prefix[0]>=2:
                yield prefix
            return
        for degree in range(1,remaining-slots+2):
            yield from feasible_degrees(prefix+[degree],remaining-degree)
    # A full 2048-way first-degree tensor has ONE feasible coefficient, not
    # thousands of recursively nested polynomial degrees or huge vandermondes.
    terms = ([1]*len(axes),) if order==len(axes) else list(feasible_degrees([],order))
    if not terms:raise ValueError('empty born interaction basis')
    vectors=[]
    for j, high in zip(axes, (max(term[i] for term in terms) for i in range(len(axes)))):
        lo,hi=map(float,bounds[j])
        if hi<=lo:raise ValueError('degenerate learned operator domain')
        q=(2*np.asarray(X[:,j],float)-(lo+hi))/(hi-lo)
        if np.any(q < -1.00000001) or np.any(q > 1.00000001):
            raise ValueError('learned operator outside validated observation domain')
        vectors.append(chebvander(np.clip(q,-1,1),high))
    return np.column_stack([np.prod([v[:,d] for v,d in zip(vectors,term)],axis=0)
                            for term in terms]),terms


def _fit_interaction(X: np.ndarray,y: np.ndarray,axes: tuple[int,...],
                     bounds: list[list[float]],order:int,ridge:float=1e-4,
                     affine_axes: tuple[int, ...] | None = None):
    """Fit the established tensor model, with train-selected sparse affine support.

    A 500-coordinate observation need not require 500 free linear parameters
    on every candidate. The full, legacy coefficient vector is preserved;
    unsupported linear coefficients are exactly zero, not omitted from the
    mathematical semantics or persistence format.
    """
    Z, terms=_interaction_columns(X,axes,bounds,order)
    if affine_axes is None:
        B=np.column_stack([np.ones(len(X)),X,Z])
    else:
        B=np.column_stack([np.ones(len(X)),X[:,list(affine_axes)],Z])
    scale=np.maximum(np.std(B,axis=0),1e-7)
    scale[0]=1.
    N=B/scale
    A=N.T@N+ridge*np.diag(np.r_[np.zeros(B.shape[1]-Z.shape[1]),np.ones(Z.shape[1])])
    fitted=np.linalg.lstsq(A,N.T@y,rcond=None)[0]/scale
    if affine_axes is None:
        return fitted,terms
    expanded=np.zeros(1+X.shape[1]+Z.shape[1],dtype=float)
    expanded[0]=fitted[0]
    expanded[1+np.asarray(affine_axes,int)]=fitted[1:1+len(affine_axes)]
    expanded[1+X.shape[1]:]=fitted[1+len(affine_axes):]
    return expanded,terms


def _threshold_interaction_feature(X: np.ndarray, axes: tuple[int, ...],
                                   thresholds: tuple[float, ...]) -> np.ndarray:
    """Executable born piecewise coordinate; no response-dependent prediction."""
    if len(axes)!=len(thresholds) or len(axes)<2:
        raise ValueError('invalid threshold composition')
    return np.prod(np.where(X[:,axes]>np.asarray(thresholds),1.,-1.),axis=1)


def _fit_threshold_interaction(X: np.ndarray, y: np.ndarray,
                               axes: tuple[int, ...], thresholds: tuple[float, ...],
                               affine_axes: tuple[int, ...] | None = None):
    z=_threshold_interaction_feature(X,axes,thresholds)
    selected=np.arange(X.shape[1]) if affine_axes is None else np.asarray(affine_axes,int)
    A=np.column_stack((np.ones(len(X)),X[:,selected],z))
    scale=np.maximum(np.std(A,axis=0),1e-7);scale[0]=1.
    w=np.linalg.lstsq(A/scale,y,rcond=None)[0]/scale
    if affine_axes is None:return w,[[1]*len(axes)]
    expanded=np.zeros(1+X.shape[1]+1)
    expanded[0]=w[0];expanded[1+selected]=w[1:-1];expanded[-1]=w[-1]
    return expanded,[[1]*len(axes)]


def _predict_threshold_interaction(X: np.ndarray, axes: tuple[int, ...],
                                    thresholds: tuple[float, ...], w: list[float]) -> np.ndarray:
    z=_threshold_interaction_feature(X,axes,thresholds)
    return np.column_stack((np.ones(len(X)),X,z))@np.asarray(w,float)


def _high_dimensional_affine_support(X: np.ndarray, y: np.ndarray,
                                     size: int = 28) -> tuple[int, ...]:
    """Delegate sparse axis evidence to the EXISTING Mathematical Invention."""
    from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
    return FunctionLanguageBirthEngine.select_historical_axis_support(X,y,size=size)


def _high_dimensional_affine_prediction(X: np.ndarray, y: np.ndarray,
                                         future: np.ndarray,
                                         support: tuple[int,...]) -> np.ndarray:
    w=np.linalg.lstsq(np.column_stack((np.ones(len(X)), X[:,list(support)])),y,rcond=None)[0]
    return np.column_stack((np.ones(len(future)),future[:,list(support)]))@w


def _high_dimensional_interaction_shells(X: np.ndarray, y: np.ndarray,
                                          budget: int, offset: int):
    """Train-only sparse discovery on an arbitrarily wide measured space.

    Screen marginal evidence, remove the supported affine component, then
    rank k-ary tensors by residual correlation. The finite search frontier
    uses the existing mathematical basis and never materializes the 2**p
    subset lattice. Selection support and projection see *only* discovery data.
    Sampling complexity still limits the detection of marginally invisible
    pure interactions. This function makes no universal recovery claim.
    """
    import heapq
    support=_high_dimensional_affine_support(X,y)
    if not support:
        return
    residual=y-_high_dimensional_affine_prediction(X,y,X,support)
    chosen=list(support)
    center=X[:,chosen]-X[:,chosen].mean(axis=0)
    Z=center/np.maximum(np.sqrt(np.mean(center*center,axis=0)),1e-12)
    keep=min(64,max(16,budget+offset))
    ranked=[]
    for k in range(1,min(4,len(chosen))+1):
        best=[]
        # The unary case means curvature, not the already fitted main effect.
        for local_axes in combinations(range(len(chosen)),k):
            axes=tuple(chosen[i] for i in local_axes)
            if k==1:
                zz=Z[:,local_axes[0]]**2
            else:
                zz=np.prod(Z[:,local_axes],axis=1)
            zz=zz-zz.mean()
            scale=float(np.linalg.norm(zz))
            if scale<1e-12:continue
            score=abs(float(zz@residual))/scale
            item=(score,axes,max(2,k))
            if len(best)<keep:heapq.heappush(best,item)
            elif item>best[0]:heapq.heapreplace(best,item)
        ranked.append(sorted(best,reverse=True))
    # Fair alternation of complexity families protects earlier representations.
    index=[0]*len(ranked)
    schedule=[]
    while len(schedule)<budget+offset:
        progress=False
        for j, pool in enumerate(ranked):
            if index[j]<len(pool):
                _,axes,order=pool[index[j]]
                index[j]+=1
                schedule.append((axes,order))
                progress=True
                if len(schedule)>=budget+offset:break
        if not progress:break
    yield from schedule[offset:offset+budget]


def _predict_interaction(X:np.ndarray, axes:tuple[int,...],bounds:list[list[float]],
                         order:int,coef:list[float]) -> np.ndarray:
    Z,_=_interaction_columns(X,axes,bounds,order)
    return np.column_stack([np.ones(len(X)),X,Z])@np.asarray(coef,float)


def _interaction_search_shells(axis_count: int, budget: int, offset: int = 0):
    """Fair, resumable finite search over *all* currently observed arities.

    Full-axis interactions are examined even when the finite work budget is
    smaller than the axis count. Other arities, including univariate curvature,
    receive their turns in the same finite schedule. Repeated episodes may
    advance `offset` instead of silently repeating the first search tranche.
    This does not claim exhaustive search of the combinatorial language.
    """
    if axis_count < 1 or budget < 0 or offset < 0:
        raise ValueError('invalid interaction axis count, budget or search offset')
    active_arity = ([1] if axis_count == 1 else
                    [axis_count] + list(range(1, axis_count)))
    pools = {k: iter(combinations(range(axis_count), k)) for k in active_arity}
    order = {k: max(2, k) for k in active_arity}
    for turn in range(offset + budget):
        k = active_arity[turn % len(active_arity)]
        try: axes = next(pools[k])
        except StopIteration:
            order[k] += 1
            pools[k] = iter(combinations(range(axis_count), k))
            axes = next(pools[k])
        if turn >= offset:
            yield axes, order[k]



def _evidence_directed_interaction_shells(X: np.ndarray, y: np.ndarray,
                                          budget: int, offset: int = 0):
    """Finite *train-only* multidimensional search over genuinely supported axes.

    The legacy fair arity shells protect the whole-axis and low-arity language;
    residual screening then allocates the remaining finite work to arbitrary
    subsets, including late-index coordinates. Screening is not validation:
    fit/selection and chronological audit use their own disjoint observations.
    No full subset lattice is allocated, and unexplored subsets remain open.
    """
    m = X.shape[1]
    if m >= 64:
        # Keep every arity, including the full observed dimensionality,
        # accessible across resumable finite tranches. Do not confuse a
        # sparse discovery budget with a maximum mathematical arity.
        from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
        eligible=FunctionLanguageBirthEngine.historical_supported_axis_indices(X)
        if not eligible:
            return
        fair=min(budget,max(1,budget//8))
        fair_offset=(offset//budget)*fair
        fair_rows=[(tuple(eligible[i] for i in local),order)
                   for local,order in _interaction_search_shells(len(eligible),fair,fair_offset)]
        seen=set(fair_rows)
        for row in fair_rows:
            yield row
        remaining=budget-len(fair_rows)
        if remaining:
            emitted=0
            for row in _high_dimensional_interaction_shells(X,y,remaining,offset):
                if row in seen:continue
                seen.add(row)
                yield row
                emitted+=1
                if emitted>=remaining:break
        return
    # Small spaces (4--7 axes) also need evidence-based subset navigation.
    # Formerly they used lexicographic shells only: with 7 shuffled channels a
    # 48-candidate tranche could miss the true interacting pair altogether.
    # Preserve the historical exhaustive shell for one to three input axes.
    if m < 4:
        yield from _interaction_search_shells(m, budget, offset)
        return
    if budget < 1 or offset < 0:
        raise ValueError('invalid directed interaction search budget/offset')
    # Guarantee a fair arity tranche; do not spend every trial on the first
    # lexicographic subsets as happened in the earlier 24-axis implementation.
    # Reserve a small, deterministic legacy/exhaustive tranche, then let
    # evidence rank the rest. With budget=48 and seven observed axes the old
    # fair=min(m, budget//2) consumed the useful selection capacity on a
    # lexicographic prefix and starved shuffled two-variable interactions.
    # A small finite tranche must still visit every observed arity: the old
    # seven-axis birth/continuation contract needs arities 1..7 even at
    # search_budget=12. Large tranches reserve the other slots for evidence
    # ranking, so shuffled coordinates are not starved.
    fair = (min(m, budget) if m <= 7 and budget <= 2*m else
            min(m, max(2, min(4, budget // 10))))
    scheduled = list(_interaction_search_shells(m, fair, 0))
    used = {(axes, order) for axes, order in scheduled}
    # Remove the main-effect subspace from the fitting targets. Scale features
    # using ONLY the discovery/training partition, never a future/audit split.
    B = np.column_stack((np.ones(len(X)), X))
    residual = y - B @ np.linalg.lstsq(B, y, rcond=None)[0]
    centered = X - X.mean(axis=0)
    sigma = np.maximum(np.sqrt(np.mean(centered**2, axis=0)), 1e-9)
    Z = centered / sigma
    # Enumerate a bounded number of interactions, not coefficients or an
    # exponential design matrix. Direct CPU scoring keeps memory O(N*p).
    best_by_arity: dict[int, list[tuple[float, tuple[int, ...]]]] = {}
    import heapq
    for arity in range(2, min(4, m) + 1):
        top = []
        keep = min(96, max(16, budget * 2))
        # Exhaustive small-arity screening when feasible; otherwise sample
        # a reproducible, uniformly spread finite subset. No combinatorial
        # explosion for future spaces with hundreds of candidate coordinates.
        combinatorial_count = math.comb(m, arity)
        if combinatorial_count <= 40_000:
            screened = combinations(range(m), arity)
        else:
            observation_seed = int.from_bytes(sha256(
                np.ascontiguousarray(X, dtype='<f8').tobytes()).digest()[:8], 'big')
            rng = np.random.default_rng(observation_seed + arity)
            distinct: set[tuple[int, ...]] = set()
            while len(distinct) < min(20_000, combinatorial_count):
                distinct.add(tuple(sorted(int(k) for k in rng.choice(m, arity, replace=False))))
            screened = sorted(distinct)
        for axes in screened:
            # Generic interaction coordinates are screened on the historical
            # training partition, independent of variable names or law labels.
            # An even response may be orthogonal to the raw centered product;
            # include its second-moment contrast without fitting a law-specific
            # expression. All candidate selection remains prior to validation.
            z = np.prod(Z[:, axes], axis=1)
            z -= np.mean(z)
            denom = float(np.linalg.norm(z))
            if denom <= 1e-10:
                continue
            score = abs(float(z @ residual)) / denom
            curved = z*z
            curved -= np.mean(curved)
            curved_norm = float(np.linalg.norm(curved))
            if curved_norm > 1e-10:
                score = max(score, abs(float(curved @ residual)) / curved_norm)
            record = (score, tuple(axes))
            if len(top) < keep:
                heapq.heappush(top, record)
            elif record > top[0]:
                heapq.heapreplace(top, record)
        best_by_arity[arity] = sorted(top, reverse=True)
    # Fair rounds across low-order interaction families: no one family can
    # starve another; ranking within a family comes only from historical data.
    ranked = []
    position = {k: 0 for k in best_by_arity}
    # Preserve single-axis nonlinear competence while expanding interaction
    # discovery. A nonlinear response in one axis can legitimately beat an
    # insufficient interaction, even when it does not recover all causes.
    # Rank these proposals on training residuals only, never on audit targets.
    if 4 <= m <= 16 and budget >= 16:
        single_scores = []
        for j in range(m):
            z = Z[:, j]
            for degree in (2, 3):
                v = z**degree
                v = v - np.mean(v)
                nrm = float(np.linalg.norm(v))
                if nrm > 1e-10:
                    single_scores.append((abs(float(v @ residual))/nrm, j, degree))
        seen_single = set()
        for _, j, degree in sorted(single_scores, reverse=True):
            if j in seen_single:
                continue
            seen_single.add(j)
            key = ((j,), degree)
            if key not in used:
                used.add(key)
                ranked.append(key)
            if len(seen_single) >= min(m, max(2, budget // 10)):
                break
    # Test a substantive selection of evidence-ranked pairs before higher
    # arities consume the fixed execution tranche.  Higher arities remain
    # reachable in this tranche and by continuation with search_offset.
    pair_rows = best_by_arity.get(2, ())
    pair_quota = min(len(pair_rows), max(1, (budget - len(scheduled)) * 2 // 3))
    for _, pair in pair_rows[:pair_quota]:
        key = (pair, 2)
        if key not in used:
            used.add(key)
            ranked.append(key)
    position[2] = pair_quota
    # A mixed even/odd interaction is not captured by the first-degree
    # tensor alone (e.g. one scale times the square of another). Retain
    # a small higher-order continuation for historically nominated pairs.
    if 4 <= m <= 16 and budget >= 16:
        for _, pair in pair_rows[:min(8, max(2, budget // 6))]:
            key = (pair, 3)
            if key not in used:
                used.add(key)
                ranked.append(key)
    while len(ranked) < budget + offset:
        progressed = False
        for arity in sorted(best_by_arity):
            rows = best_by_arity[arity]
            i = position[arity]
            if i >= len(rows):
                continue
            position[arity] = i + 1
            key = (rows[i][1], max(2, arity))
            if key not in used:
                used.add(key)
                ranked.append(key)
            progressed = True
            if len(ranked) >= budget + offset:
                break
        if not progressed:
            break
    schedule = scheduled + ranked
    if len(schedule) < offset + budget:
        for candidate in _interaction_search_shells(m, offset + budget + len(schedule), 0):
            if candidate not in used:
                used.add(candidate)
                schedule.append(candidate)
                if len(schedule) >= offset + budget:
                    break
    yield from schedule[offset:offset + budget]


# F9: born executable semantics live in the mathematical coordinate space,
# never in recurrent neural weights. A tensor coordinate is a measured k-ary
# interaction, not an a-priori scientific equation or an unknown-to-math law.
def _semantic_coordinate(X: np.ndarray, axes: tuple[int, ...],
                         centers: list[float], radii: list[float]) -> np.ndarray:
    """Compute T_(1,...,1) in a learned finite-dimensional product space."""
    from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
    return OperatorLanguageBirthEngine.evaluate_tensor_coordinate(
        X,axes=axes,centers=centers,radii=radii)


def _semantic_geometry(X: np.ndarray) -> tuple[list[float], list[float], list[list[float]]]:
    centers = np.mean(X, axis=0)
    radii = np.maximum(np.max(np.abs(X-centers), axis=0), 1e-10)
    # Domain of admissible prediction is frozen by the original observations.
    bounds = [[float(np.min(X[:, j])-.05*np.ptp(X[:, j])),
               float(np.max(X[:, j])+.05*np.ptp(X[:, j]))]
              for j in range(X.shape[1])]
    return centers.tolist(), radii.tolist(), bounds


def _semantic_coefficients(X: np.ndarray, y: np.ndarray, axes: tuple[int, ...],
                           centers: list[float], radii: list[float]) -> np.ndarray:
    z = _semantic_coordinate(X, axes, centers, radii)
    return model_fit(X, y, z)


def _semantic_eval(X: np.ndarray, axes: tuple[int, ...], centers: list[float],
                   radii: list[float], coefficients: list[float]) -> np.ndarray:
    z = _semantic_coordinate(X, axes, centers, radii)
    return model_predict(X, z, np.asarray(coefficients, dtype=float))


# F11: discovery constructs an executable *conditional algorithm* from
# observation-conditioned residual geometry. The Mathematical Invention VM
# executes the frozen program, without neurons and without a world-law catalog.
def _born_program_fit(X: np.ndarray, y: np.ndarray, centers: list[float],
                      radii: list[float], *, search_budget: int,
                      depth_budget: int, neural_enabled: bool) -> tuple[dict, dict]:
    from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as Math
    X=np.asarray(X,float);y=np.asarray(y,float)
    m=X.shape[1]; Z=(X-np.asarray(centers))/np.asarray(radii)
    stats={'proposed_predicates':0,'examined_predicates':0,'born_branches':0,
           'neural_search_enabled':neural_enabled,'neural_ranked_hypotheses':0}
    def fit_affine(ids):
        B=np.column_stack((np.ones(len(ids)),X[ids]))
        coef=np.linalg.lstsq(B,y[ids],rcond=None)[0]
        return {'tag':'affine','coefficients':coef.tolist()},y[ids]-B@coef
    def grow(ids,level):
        leaf,residual=fit_affine(ids)
        if (level>=depth_budget or len(ids)<max(64,12*m)
                or float(np.mean(residual*residual))<1e-12):
            return leaf
        z=Z[ids]; med=float(np.median(residual))
        pos=z[residual>med];neg=z[residual<=med]
        if len(pos)<m+6 or len(neg)<m+6:return leaf
        cov=(z-z.mean(0)).T@(z-z.mean(0))/max(1,len(z)-1)
        cov += 0.025*np.eye(m)  # regularized discrimination, no learned weights
        hi=z[residual>=np.quantile(residual,.8)]
        lo=z[residual<=np.quantile(residual,.2)]
        directions=[np.linalg.solve(cov,pos.mean(0)-neg.mean(0)),
                    np.linalg.solve(cov,hi.mean(0)-lo.mean(0)),
                    np.linalg.solve(cov,z.T@residual/len(ids))]
        # The complete finite-dimensional linear predicate carrier includes
        # elementary directions and pairwise contrasts. Their *selection and
        # conditional program topology* are born from observations; no named
        # target formula, threshold, or branch equation is provided.
        for a in range(m):
            e=np.zeros(m);e[a]=1.;directions.append(e)
        for a,b in combinations(range(m),2):
            e=np.zeros(m);e[a]=1.;e[b]=-1.;directions.append(e)
            e2=np.zeros(m);e2[a]=1.;e2[b]=1.;directions.append(e2)
        # Neuron-like recurrent messages rank *data-born* predicate proposals.
        activity=[]
        for d in directions:
            mag=float(np.linalg.norm(d))
            if mag<1e-8:activity.append(0.);continue
            proj=z@(d/mag)
            den=float(np.linalg.norm(proj-proj.mean())*np.linalg.norm(residual))
            correlations=abs(float((proj-proj.mean())@residual))/max(den,1e-13)
            separation=0.
            for cut in np.quantile(proj,[.25,.5,.75]):
                mask=proj<=cut
                if mask.sum() and (~mask).sum():
                    separation=max(separation,abs(float(residual[mask].mean()-residual[~mask].mean()))
                                   *float(np.sqrt(mask.mean()*(~mask).mean()))
                                   /max(float(np.std(residual)),1e-12))
            activity.append(correlations+separation)
        scores=np.asarray(activity,float)
        if neural_enabled:
            adj=np.abs(np.column_stack(directions).T)
            norm=np.maximum(np.sum(adj,axis=1,keepdims=True),1e-12)
            adj=adj/norm
            graph=sparse.bmat([[None,sparse.csr_matrix(adj.T)],
                               [sparse.csr_matrix(adj),None]],format='csr')
            signal=np.r_[np.abs(z.T@residual)/(len(ids)*max(float(np.std(residual)),1e-9)),scores]
            pulse=np.zeros(len(signal))
            for _ in range(4):pulse=np.tanh(.3*pulse+graph@pulse+.4*signal)
            order=sorted(range(len(directions)),key=lambda k:-float(pulse[m+k]))
            stats['neural_ranked_hypotheses']+=len(directions)
        else:
            order=list(range(len(directions)))
        best=None
        before=float(np.sum(residual*residual))
        minleaf=max(m+8,20)
        for j in order[:max(1,search_budget)]:
            d=directions[j]; size=float(np.linalg.norm(d))
            if size<1e-8:continue
            normal=d/size
            projection=z@normal
            for tau in np.quantile(projection,[.25,.375,.5,.625,.75]):
                stats['proposed_predicates']+=1
                left=ids[projection<=tau];right=ids[projection>tau]
                if min(len(left),len(right))<minleaf:continue
                left_program,left_res=fit_affine(left)
                right_program,right_res=fit_affine(right)
                mse=float(left_res@left_res+right_res@right_res)
                stats['examined_predicates']+=1
                # Complexity penalty controls memorization of response noise.
                objective=mse+before*0.025*(m+2)/max(1,len(ids))
                if best is None or objective<best[0]:
                    best=(objective,mse,normal,float(tau),left,right)
        if best is None or best[1] >= .86*before:
            return leaf
        _,_,normal,tau,left,right=best
        stats['born_branches']+=1
        return {'tag':'conditional','normal':normal.tolist(),'threshold':tau,
                'when_leq':grow(left,level+1), 'when_gt':grow(right,level+1)}
    result=grow(np.arange(len(X)),0)
    if result['tag']=='conditional':
        # Local structural typing before persistence and long-range transfer.
        Math.compile_observational_program(axis_ids=[f'a{j}' for j in range(m)],program=result)
    return result,stats


class AtlasGenesisBrain:
    """Blank-state, neural-assisted representation proposer, part of Atlas Neural Emulator.

    Mutable scientific learning is external to the release; no canonical axis
    or world trust registry can be modified by this class.
    """
    def __init__(self, path: str | Path, *, memory_enabled: bool = True):
        self.path = Path(path)
        self.memory_enabled = memory_enabled
        self.state = self._load() if self.path.exists() and memory_enabled else self._blank()
        self._last_saved_digest = self.state["digest"]

    @staticmethod
    def _blank() -> dict[str, Any]:
        d = {'schema': GENESIS_SCHEMA, 'nodes': {}, 'junctions': [], 'worlds_seen': 0,
             'observations_seen': 0, 'cumulative_reward': 0.0, 'transfer_outcomes': [],
             'training_archive_loaded': False, 'pretrained_weights_loaded': False,
             'external_sci_knowledge_loaded': False}
        d['digest'] = fingerprint(d)
        return d

    def _load(self) -> dict[str, Any]:
        d = json.loads(self.path.read_text(encoding='utf-8'))
        if d.get('schema') != GENESIS_SCHEMA or d.get('digest') != fingerprint({k: v for k, v in d.items() if k != 'digest'}):
            raise ValueError('Genesis memory is invalid or tampered')
        if d.get('training_archive_loaded') or d.get('pretrained_weights_loaded') or d.get('external_sci_knowledge_loaded'):
            raise ValueError('Genesis cannot load pretrained knowledge')
        return d

    def save(self) -> None:
        if not self.memory_enabled:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {k: v for k, v in self.state.items() if k != "digest"}
        payload["digest"] = fingerprint(payload)
        lock = self.path.with_suffix(".lock")
        with lock.open("a+") as lockfile:
            fcntl.flock(lockfile.fileno(), fcntl.LOCK_EX)
            actual = self._load()["digest"] if self.path.exists() else self._blank()["digest"]
            if actual != self._last_saved_digest:
                raise ValueError("concurrent Genesis memory update: reload before saving")
            tmp = self.path.with_name(self.path.name + "." + str(os.getpid()) + ".tmp")
            try:
                tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
                os.replace(tmp, self.path)
            finally:
                tmp.unlink(missing_ok=True)
        self.state = payload
        self._last_saved_digest = payload["digest"]

    def invent_observational_operator(self, X: np.ndarray, y: np.ndarray, *,
                                      search_budget: int = 80, min_validation_gain: float = 0.03,
                                      episode_id: str = 'RESEARCH-LOCAL',
                                      legacy_programs: Iterable[tuple] | None = None,
                                      validation_style: str = 'INTERLEAVED',
                                      search_offset: int = 0) -> dict[str,Any]:
        """Discover a typed, executable *empirical interaction operator*.

        Independent mathematical construction: a multivariate Chebyshev
        interaction is fitted from measured coordinates and responses. Neither
        a physical law, an operator name, nor hidden future target is loaded.
        A finite search tranche considers axis pairs and increasing degree;
        search_budget is NOT a permanent bound on operation arity or degree.

        Scientific limit: this invents a research-local numerical function of
        observed coordinates. Polynomial compositions themselves are not new
        to global mathematics; cross-domain transfer and WORLD require fresh
        external verification. Does not modify the previous Genesis search.
        """
        X=np.asarray(X,float);y=np.asarray(y,float)
        if (X.ndim!=2 or y.shape!=(len(X),) or X.shape[1]<1 or len(X)<55
                or not np.all(np.isfinite(X)) or not np.all(np.isfinite(y))):
            raise ValueError('operator birth requires >=55 finite paired observations and >=1 axis')
        if search_budget<1 or search_offset<0 or not 0<=min_validation_gain<1:
            raise ValueError('invalid finite invention budget, search offset or validation gain')
        legacy_programs=tuple(legacy_programs or ())
        # Search / internal qualification never sees future target-world responses.
        # CHRONOLOGICAL reserves a separate late audit that cannot select the
        # constructor; INTERLEAVED preserves previous non-time-series semantics.
        if validation_style == 'CHRONOLOGICAL':
            indices = np.arange(len(y))
            cut_search = int(0.60 * len(y))
            cut_audit = int(0.80 * len(y))
            t = indices < cut_search
            v = (indices >= cut_search) & (indices < cut_audit)
            audit = indices >= cut_audit
        elif validation_style == 'INTERLEAVED':
            v=np.arange(len(y))%5==0;t=~v
            audit = None
        else:
            raise ValueError('unknown empirical operator validation design')
        n=int(t.sum()); m=X.shape[1]
        # Historical-only support selection; the observed dimension is never
        # truncated. Avoid an underdetermined 500-coefficient affine model when
        # the amount of independent evidence is insufficient.
        affine_support=(_high_dimensional_affine_support(X[t],y[t])
                        if m>=64 else None)
        bounds=[]
        for j in range(m):
            # No distributional information from chronological audit observations
            # may tune the candidate's applicability domain.
            lo=float(X[t,j].min());hi=float(X[t,j].max());spread=max(hi-lo,1e-8)
            bounds.append([lo-0.15*spread,hi+0.15*spread])
        attempts=[]
        attempt_diagnostics={'generated':0,'outside_historical_fit_domain':0,
                             'unsupported_numerical_fit':0,'nonfinite_validation':0}
        for axes,order in _evidence_directed_interaction_shells(
                X[t], y[t], search_budget, search_offset):
            attempt_diagnostics['generated']+=1
            try:
                w,terms=_fit_interaction(X[t],y[t],axes,bounds,order,
                                         affine_axes=affine_support)
                pred=_predict_interaction(X[v],axes,bounds,order,w.tolist())
                if not np.all(np.isfinite(pred)):
                    attempt_diagnostics['nonfinite_validation']+=1
                    continue
            except ValueError as exc:
                key=('outside_historical_fit_domain'
                     if 'outside validated observation domain' in str(exc)
                     else 'unsupported_numerical_fit')
                attempt_diagnostics[key]+=1
                continue
            except (np.linalg.LinAlgError,FloatingPointError):
                attempt_diagnostics['unsupported_numerical_fit']+=1
                continue
            loss=float(np.mean((pred-y[v])**2))
            penalty=float(np.var(y[t]))*len(terms)/(max(1,n))*0.03
            attempts.append({'axes':list(axes),'order':order,'validation_mse':loss,
                             'selection_score':loss+penalty,'num_interaction_terms':len(terms),
                             'family':'CONTINUOUS_CHEBYSHEV'})
        # Representation change is proposed by the EXISTING Mathematical Invention
        # using conditional higher moments of training residuals, not by a second
        # planner or a physical-domain special case. The inner/audit responses
        # are unavailable to candidate generation.
        from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
        conditional = (FunctionLanguageBirthEngine.rank_conditional_moment_representations(
            X[t],y[t],max_candidates=max(4,min(12,search_budget//4))) +
            FunctionLanguageBirthEngine.birth_binary_joint_representation(X[t],y[t]))
        for proposal in conditional:
            axes=tuple(proposal['axes']); thresholds=tuple(proposal['thresholds'])
            if proposal['family']!='BINARY_FINITE_FIELD_JOINT':
                thresholds=FunctionLanguageBirthEngine.refine_conditional_thresholds(
                    X[t],y[t],axes,thresholds)
            try:
                w,terms=_fit_threshold_interaction(X[t],y[t],axes,thresholds,
                                                    affine_axes=affine_support)
                pred=_predict_threshold_interaction(X[v],axes,thresholds,w.tolist())
            except (ValueError,np.linalg.LinAlgError):continue
            if not np.isfinite(pred).all():continue
            loss=float(np.mean((pred-y[v])**2))
            # Penalize a newly activated representation; do not reward mere
            # search breadth or assign scientific novelty to an old operation.
            penalty=float(np.var(y[t]))*(2*math.log1p(max(1,m)))/max(n,1)
            attempts.append({'axes':list(axes),'order':len(axes),
                             'thresholds':list(thresholds),'family':proposal['family'],
                             'validation_mse':loss,'selection_score':loss+penalty,
                             'num_interaction_terms':1})
        # Degree/axis structure chosen solely on already observed validation.
        if not attempts:
            # A distribution shift or unsupported input domain is a legitimate
            # negative research outcome, never grounds to abort the organism.
            unresolved={'schema':'atlas-genesis-empirical-operation/v1',
                'status':'UNRESOLVED_NO_SUPPORTED_OPERATOR_IN_HISTORICAL_DOMAIN',
                'episode_id':str(episode_id),'operation':None,
                'input_arity':m,'axis_pair':None,'axis_tuple':[],
                'operator_arity':0,'order':None,'domain_bounds':bounds,
                'coefficients':[],'basis_terms':[],
                'attempts_evaluated':0,'search_offset':search_offset,
                'search_diagnostics':attempt_diagnostics,
                'rejected_candidate_is_global_law_refutation':False,
                'search_budget':search_budget,'observed_axis_count':m,
                'training_observation_count':len(y),
                'input_digest':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                'response_digest':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
                'validation_design':validation_style,'test_targets_read':False,
                'external_world_attestation':False,'scientific_law_promotion':False}
            unresolved['digest']=fingerprint(unresolved)
            return unresolved
        best=min(attempts,key=lambda r:(r['selection_score'],r['order'],r['axes']))
        a=tuple(best['axes']); degree=int(best['order'])
        # Once selection/audit semantics are fixed, the final deployable
        # domain may be built from ALL historical observations, but never from
        # prospective future inputs or responses. This avoids a frozen receipt
        # that cannot even replay the observations it was trained on.
        full_bounds=[]
        for j in range(m):
            lo=float(np.min(X[:,j]));hi=float(np.max(X[:,j]));spread=max(hi-lo,1e-8)
            full_bounds.append([lo-0.15*spread,hi+0.15*spread])
        chosen_family=best.get('family','CONTINUOUS_CHEBYSHEV')
        chosen_thresholds=tuple(best.get('thresholds',()))
        if chosen_family in ('CONDITIONAL_THRESHOLD_MOMENT','BINARY_FINITE_FIELD_JOINT'):
            w,terms=_fit_threshold_interaction(X,y,a,chosen_thresholds,
                                                affine_axes=affine_support)
        else:
            w,terms=_fit_interaction(X,y,a,full_bounds,degree,
                                     affine_axes=affine_support)
        # Baseline is the unchanged affine projection over the same inner folds.
        B_t=np.column_stack([np.ones(n),X[t]])
        B_v=np.column_stack([np.ones(int(v.sum())),X[v]])
        if affine_support is None:
            wc=np.linalg.lstsq(B_t,y[t],rcond=None)[0]
            base_prediction=B_v@wc
        else:
            base_prediction=_high_dimensional_affine_prediction(
                X[t],y[t],X[v],affine_support)
        base_mse=float(np.mean((base_prediction-y[v])**2))
        # Preservation of earlier competence is an epistemic obligation,
        # not merely keeping old code on disk. New operators must beat the
        # best old candidate under exactly the same inner validation split.
        legacy_checked=0
        for p_old in legacy_programs or ():
            with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                z=calc(p_old,X)
            if not np.isfinite(z).all() or np.max(np.abs(z))>1e12:continue
            try:
                w_old=model_fit(X[t],y[t],z[t])
                yh_old=model_predict(X[v],z[v],w_old)
            except np.linalg.LinAlgError:continue
            if np.isfinite(yh_old).all():
                base_mse=min(base_mse,float(np.mean((yh_old-y[v])**2)))
                legacy_checked+=1
        gain=(base_mse-best['validation_mse'])/max(base_mse,1e-12) if base_mse>max(1e-14,1e-7*float(np.var(y))) else 0.0
        audit_mse = None
        audit_baseline_mse = None
        audit_gain = None
        if audit is not None:
            # Refit only on the earlier 80%; the final 20% is never used to
            # choose axes, degree, or coefficients for this internal audit.
            historical = ~audit
            if chosen_family in ('CONDITIONAL_THRESHOLD_MOMENT','BINARY_FINITE_FIELD_JOINT'):
                audited_weights,_ = _fit_threshold_interaction(
                    X[historical],y[historical],a,chosen_thresholds,
                    affine_axes=affine_support)
            else:
                audited_weights,_ = _fit_interaction(
                    X[historical],y[historical],a,bounds,degree,
                    affine_axes=affine_support)
            try:
                if chosen_family in ('CONDITIONAL_THRESHOLD_MOMENT','BINARY_FINITE_FIELD_JOINT'):
                    domain=np.asarray(bounds,float)
                    if (np.any(X[audit][:,list(a)]<domain[list(a),0]) or
                        np.any(X[audit][:,list(a)]>domain[list(a),1])):
                        raise ValueError('threshold interaction outside supported audit axis domain')
                    audit_pred=_predict_threshold_interaction(
                        X[audit],a,chosen_thresholds,audited_weights.tolist())
                else:
                    audit_pred=_predict_interaction(
                        X[audit],a,bounds,degree,audited_weights.tolist())
                audit_mse = float(np.mean((audit_pred-y[audit])**2))
            except ValueError:
                # Unsupported held-out inputs are negative evidence; they may
                # never count as a successful invented operator.
                audit_mse = None
            audit_linear = np.column_stack([np.ones(int(historical.sum())),X[historical]])
            audit_null = np.column_stack([np.ones(int(audit.sum())),X[audit]])
            if affine_support is None:
                audit_coefficients = np.linalg.lstsq(audit_linear,y[historical],rcond=None)[0]
                audit_baseline_prediction=audit_null@audit_coefficients
            else:
                audit_baseline_prediction=_high_dimensional_affine_prediction(
                    X[historical],y[historical],X[audit],affine_support)
            audit_baseline_mse = float(np.mean((audit_baseline_prediction-y[audit])**2))
            for p_old in legacy_programs or ():
                with np.errstate(invalid='ignore',divide='ignore',over='ignore'):
                    z = calc(p_old,X)
                if not np.isfinite(z).all() or np.max(np.abs(z))>1e12:
                    continue
                try:
                    old_weights = model_fit(X[historical],y[historical],z[historical])
                    old_pred = model_predict(X[audit],z[audit],old_weights)
                except np.linalg.LinAlgError:
                    continue
                if np.isfinite(old_pred).all():
                    audit_baseline_mse = min(audit_baseline_mse,float(np.mean((old_pred-y[audit])**2)))
            audit_gain = ((audit_baseline_mse-audit_mse)/max(audit_baseline_mse,1e-12)
                if audit_mse is not None and audit_baseline_mse>max(1e-14,1e-7*float(np.var(y))) else -1.0)
        # Reuse the Mathematical Invention identifiability diagnostic.  Search
        # and prediction may remain useful even when axis identity is ambiguous;
        # a predictive fit must NEVER be labeled a uniquely recovered law.
        axis_equivalence = FunctionLanguageBirthEngine.identify_axis_support_equivalence(
            X[t], a)
        survived = gain>=min_validation_gain and (audit is None or audit_gain>=min_validation_gain)
        frozen={'schema':'atlas-genesis-empirical-operation/v1',
                'status':'FROZEN_RESEARCH_LOCAL_OPERATOR' if survived else 'REJECTED_INSUFFICIENT_VALIDATION_GAIN',
                'operation':('OBSERVATION_BORN_UNIVARIATE_NONLINEARITY' if len(a)==1
                    else 'OBSERVATION_BORN_MULTIVARIATE_INTERACTION'),
                'semantics':('affine_part_plus_threshold_sign_interaction'
                             if chosen_family in ('CONDITIONAL_THRESHOLD_MOMENT','BINARY_FINITE_FIELD_JOINT')
                             else 'affine_part_plus_tensor_chebyshev_interaction'),
                'representation_family':chosen_family,
                'learned_thresholds':list(chosen_thresholds),
                'representation_change_not_global_mathematical_novelty':True,
                'input_arity':m,'axis_pair':list(a) if len(a)==2 else None,
                'axis_tuple':list(a),'operator_arity':len(a),'order':degree,
                'domain_bounds':full_bounds,'basis_terms':terms,
                'coefficients':list(map(float,w)),
                'training_observation_count':len(y),
                'input_digest':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                'response_digest':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
                'episode_id':str(episode_id),
                'inner_validation_mse':best['validation_mse'],
                'inner_baseline_mse':base_mse,'relative_inner_gain':float(gain),
                'validation_design':validation_style,
                'historical_audit_mse':audit_mse,
                'historical_audit_baseline_mse':audit_baseline_mse,
                'historical_audit_relative_gain':audit_gain,
                'historical_audit_is_independent_physical_world':False,
                'attempts_evaluated':len(attempts),
                'search_diagnostics':attempt_diagnostics,
                'rejected_candidate_is_global_law_refutation':False,
                'search_offset':search_offset,'search_budget':search_budget,
                'observed_axis_count':m,
                'train_only_sparse_affine_axes':list(affine_support) if affine_support is not None else None,
                'high_dimensional_search_is_not_exhaustive':bool(m>=64),
                'arities_evaluated':sorted({len(a['axes']) for a in attempts}),
                'combinatorial_search_exhausted':False,
                'competing_legacy_expressions_checked':legacy_checked,
                'axis_support_identifiability':axis_equivalence,
                'physical_axis_identity_established':False,
                'identity_claim':'new_executable_operator_to_Atlas_not_a_new_mathematical_theorem',
                'discovery_status':'EMPIRICAL_PREDICTIVE_HYPOTHESIS',
                'test_targets_read':False,'external_world_attestation':False,
                'scientific_law_promotion':False}
        frozen['digest']=fingerprint(frozen)
        return frozen

    @staticmethod
    def propose_observationally_equivalent_operators(
        frozen: Mapping[str, Any], historical_inputs: np.ndarray,
        *, relative_tolerance: float = 1e-10,
    ) -> list[dict[str, Any]]:
        """Derive research-local alternative operators from actually indistinguishable channels.

        Exact observational aliases admit an axis substitution without refitting
        the frozen coefficients. Proportional/affine aliases require their own
        typed change-of-coordinate proof and are deliberately not rewritten here.
        """
        from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
        X = np.asarray(historical_inputs, dtype=float)
        if X.ndim != 2 or X.shape[1] != int(frozen.get('input_arity', -1)) or not np.isfinite(X).all():
            raise ValueError('historical inputs must match frozen axis arity')
        if frozen.get('digest') != fingerprint({k: v for k, v in frozen.items() if k != 'digest'}):
            raise ValueError('frozen operator was altered')
        if frozen.get('input_digest') != sha256(np.ascontiguousarray(X, dtype='<f8').tobytes()).hexdigest():
            raise ValueError('historical inputs not bound to frozen operator')
        if frozen.get('status') != 'FROZEN_RESEARCH_LOCAL_OPERATOR':
            return []
        selected = tuple(int(i) for i in frozen['axis_tuple'])
        if len(selected) == 0 or len(selected) > 4:
            # Higher-order tensor rewrites require a bounded continuation.
            return []
        if not (0 < relative_tolerance <= 1e-6):
            raise ValueError('invalid observational equivalence tolerance')
        if len(X) < 4:
            return []
        generated = []
        encountered = set()
        for position, current in enumerate(selected):
            for alternate in range(X.shape[1]):
                if alternate == current:
                    continue
                # Exact equality in existing units, not scale-equivalence across
                # different physical types. The symmetry is only observational.
                scale = max(1.0, float(np.max(np.abs(X[:, current]))),
                            float(np.max(np.abs(X[:, alternate]))))
                if np.max(np.abs(X[:, current] - X[:, alternate])) > relative_tolerance * scale:
                    continue
                new_axes = list(selected); new_axes[position] = alternate
                if len(set(new_axes)) != len(new_axes):
                    # Existing tensor IR explicitly forbids repeated source axes.
                    continue
                key = tuple(new_axes)
                if key in encountered:
                    continue
                encountered.add(key)
                row = dict(frozen)
                row['axis_tuple'] = new_axes
                row['axis_pair'] = new_axes if len(new_axes) == 2 else None
                row['axis_support_identifiability'] = FunctionLanguageBirthEngine.identify_axis_support_equivalence(X, list(dict.fromkeys(new_axes)))
                row['alias_counterfactual'] = {
                    'source_operator_digest': frozen['digest'],
                    'original_axis': current, 'equivalent_axis': alternate,
                    'substitution_position': position,
                    'historical_input_digest': frozen['input_digest'],
                    'substitution': 'HISTORICALLY_POINTWISE_EQUAL_CHANNELS',
                    'new_independently_fitted_theory': False,
                    'causal_axis_identity_established': False,
                }
                row.pop('digest', None)
                row['digest'] = fingerprint(row)
                generated.append(row)
                if len(generated) >= 24:
                    return generated
        return generated

    @staticmethod
    def predict_invented_operator(frozen: Mapping[str,Any],X:np.ndarray) -> np.ndarray:
        if frozen.get('digest')!=fingerprint({k:v for k,v in frozen.items() if k!='digest'}):
            raise ValueError('invented operator frozen receipt changed')
        if frozen.get('status')!='FROZEN_RESEARCH_LOCAL_OPERATOR':
            raise ValueError('operator not supported by its observed validation')
        if frozen.get('schema')!='atlas-genesis-empirical-operation/v1':
            raise ValueError('unknown executable operator schema')
        X=np.asarray(X,float)
        if X.ndim!=2 or X.shape[1]!=frozen['input_arity'] or not np.isfinite(X).all():
            raise ValueError('invented operation input mismatch')
        bounds = np.asarray(frozen['domain_bounds'],dtype=float)
        if bounds.shape != (X.shape[1],2) or np.any(X<bounds[:,0]) or np.any(X>bounds[:,1]):
            raise ValueError('invented operation is outside frozen applicability bounds')
        axes=tuple(frozen.get('axis_tuple') or frozen['axis_pair'])
        if frozen.get('semantics')=='affine_part_plus_threshold_sign_interaction':
            out=_predict_threshold_interaction(X,axes,tuple(frozen['learned_thresholds']),
                                               frozen['coefficients'])
        else:
            out=_predict_interaction(X,axes,frozen['domain_bounds'],
                                     frozen['order'],frozen['coefficients'])
        if not np.isfinite(out).all():raise ValueError('invented operation output invalid')
        return out

    def remember_invented_operator(self,receipt:Mapping[str,Any]) -> dict[str,Any]:
        """Append-only research experience, isolated from canonical knowledge."""
        if not self.memory_enabled:return {'status':'MEMORY_RESET_CONTROL'}
        if receipt.get('digest')!=fingerprint({k:v for k,v in receipt.items() if k!='digest'}):
            raise ValueError('invalid invented operator receipt digest')
        if receipt.get('schema')!='atlas-genesis-empirical-operation/v1':
            raise ValueError('non-empirical operator cannot enter genesis memory')
        history=self.state.setdefault('born_operator_research_receipts',[])
        for old in history:
            if old['episode_id']==receipt['episode_id']:
                if old['digest']!=receipt['digest']:
                    raise ValueError('conflicting invention for same episode')
                return {'status':'RESEARCH_OPERATOR_ALREADY_RECORDED',
                        'memory_digest':self.state['digest']}
        history.append(dict(receipt));self.save()
        return {'status':'NEW_RESEARCH_OPERATOR_REMEMBERED',
                'count':len(history),'memory_digest':self.state['digest'],
                'law_promotion':False}

    def invent_neural_operator_structure(self, X: np.ndarray, y: np.ndarray, *,
                                        episode_id: str, search_budget: int = 36,
                                        min_validation_gain: float = 0.03,
                                        legacy_programs: Iterable[tuple] = (),
                                        neural_enabled: bool = False,
                                        validation_style: str = 'INTERLEAVED',
                                        axis_dimensions: Iterable[Iterable[float] | None] | None = None) -> dict[str, Any]:
        """Observation-driven recurrent topology grows executable ASTs, not a fixed fit basis.

        Recurrent activity selects which AST node is allowed to grow next. Every
        constructor has existing generic Atlas mathematical semantics. No law
        names, pretrained weights, hidden outcomes or canonical facts enter.
        `neural_enabled=False` is a matched computational ablation of this same
        search, NOT a purported second intelligence.
        """
        X=np.asarray(X,dtype=float); y=np.asarray(y,dtype=float)
        if (X.ndim!=2 or y.shape!=(len(X),) or len(y)<60 or X.shape[1]<2
            or not np.isfinite(X).all() or not np.isfinite(y).all()):
            raise ValueError('structure birth requires >=60 finite paired observations and >=2 axes')
        if not str(episode_id).strip() or search_budget<8 or not 0<=min_validation_gain<1:
            raise ValueError('invalid structure birth episode or finite search budget')
        if validation_style not in ('INTERLEAVED', 'CHRONOLOGICAL'):
            raise ValueError('unsupported neural structure validation style')
        # The universal physical research cycle uses strictly forward evidence.
        # Existing explicit neural experiments retain their historical default.
        if validation_style == 'CHRONOLOGICAL':
            cut = int(.8 * len(y))
            t = np.arange(len(y)) < cut
            v = ~t
        else:
            v = np.arange(len(y)) % 5 == 0
            t = ~v
        A=np.column_stack((np.ones(int(t.sum())), X[t]));
        null_weight=np.linalg.lstsq(A,y[t],rcond=None)[0]
        residual=y[t]-A@null_weight
        resid_norm=max(float(np.linalg.norm(residual)),1e-14)
        typed_axes = list(axis_dimensions) if axis_dimensions is not None else None
        if typed_axes is not None:
            if len(typed_axes) != X.shape[1]:
                raise ValueError('AST dimension count differs from feature count')
            from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
        def probe(expr):
            if typed_axes is not None:
                typing = OperatorLanguageBirthEngine.check_neural_ast_dimensions(
                    expr, input_units=['1' if d is not None and not any(d) else '?'
                                             for d in typed_axes],
                    output_unit='1', input_dimensions=typed_axes,
                    output_dimension=[0]*7)
                if typing['status'] == 'DIMENSIONALLY_INVALID':
                    return None
            with np.errstate(over='ignore',divide='ignore',invalid='ignore'):
                values=calc(expr,X)
            if not np.isfinite(values).all() or np.max(np.abs(values))>1e7:
                return None
            # Excitation is derived only from observed train rows, with the
            # affine measurement response projected away to avoid an axis bias.
            z=values[t]; projected=z-A@np.linalg.lstsq(A,z,rcond=None)[0]
            denom=resid_norm*float(np.linalg.norm(projected))
            cue=float(abs(residual@projected)/denom) if denom>1e-12 else 0.
            try:
                coef=model_fit(X[t],y[t],values[t]);pred=model_predict(X[v],values[v],coef)
                mse=float(np.mean(np.square(pred-y[v])))
            except (ValueError,np.linalg.LinAlgError,FloatingPointError):
                return None
            if not math.isfinite(mse):return None
            return values,cue,mse
        # The previous Atlas hypothesis list remains intact and participates
        # in the very same observed validation contest.
        baseline=float(np.mean(np.square(np.column_stack((np.ones(int(v.sum())),X[v]))@null_weight-y[v])))
        old_set=set()
        for old in legacy_programs:
            old=to_tuple(old);old_set.add(token(old))
            result=probe(old)
            if result is not None: baseline=min(baseline,result[2])
        nodes={}; attempts=0; edges=[]; birth_order=[]
        def add(expr):
            nonlocal attempts
            if attempts>=search_budget:return
            name=token(expr)
            if name in nodes:return
            attempts+=1
            result=probe(expr)
            if result is None:return
            _,cue,loss=result
            deps=[token(c) for c in expr[1:] if isinstance(c,tuple)]
            nodes[name]={'expr':expr,'cue':cue,'mse':loss,'parents':deps,'born_at':len(nodes)}
            birth_order.append(name)
            for d in deps:
                if d in nodes: edges.append((d,name))
        # Structural seeds are mathematical vocabulary, not fitted expressions
        # or examples of external domain laws. Every finite tranche may include
        # more axes; no pre-established pair list is the learned operator.
        axes=[('axis',i) for i in range(X.shape[1])]
        for axis in axes:add(axis)
        for i,a in enumerate(axes):
            for b in axes[i+1:]:
                add(('mul',a,b))
                if attempts>=search_budget:break
            if attempts>=search_budget:break
        expanded=set();activation_snapshots=[]
        unary=('sin','cos','tanh','square','abs')
        while attempts<search_budget:
            names=list(nodes)
            if not names:break
            idx={name:i for i,name in enumerate(names)}
            rr=[];cc=[];ww=[]
            for parent,child in edges:
                if parent in idx and child in idx:
                    # These edges exist only when the expression node is born.
                    rr.extend([idx[parent],idx[child]]);cc.extend([idx[child],idx[parent]]);ww.extend([1.,1.])
            graph=sparse.coo_matrix((ww,(rr,cc)),shape=(len(names),len(names))).tocsr()
            deg=np.asarray(graph.sum(axis=1)).ravel()
            norm=np.divide(1.,np.sqrt(deg),where=deg>0,out=np.zeros(len(deg)))
            graph=(sparse.diags(norm)@graph@sparse.diags(norm)).tocsr()
            u=np.asarray([nodes[name]['cue'] for name in names],float)
            x=np.zeros(len(names),float)
            if neural_enabled:
                for _ in range(4):x=np.tanh(0.2*x+graph@x+0.45*u)
            else:x.fill(0.)
            activation_snapshots.append({'node_count':len(names),'top_activities':[
                {'program':names[k],'activity':round(float(x[k]),8)}
                for k in np.argsort(-x,kind='stable')[:4]]})
            available=[name for name in names if name not in expanded]
            if not available:break
            if neural_enabled:
                # Genuine causal use of recurrent graph: its pulse determines
                # which AST branches receive the next scarce construction steps.
                available.sort(key=lambda name:(-float(x[idx[name]]),-nodes[name]['cue'],name))
            else:
                # Matched-cost no-neural ablation, independent of hidden truth.
                available.sort()
            parent_name=available[0];expanded.add(parent_name)
            parent=nodes[parent_name]['expr']
            for op in unary:
                add((op,parent))
                if attempts>=search_budget:break
            # Binary continuations preserve the native compositional grammar.
            # Additional axes and arbitrary finite nesting remain possible.
            if attempts<search_budget:
                for axis in axes:
                    for op in ('mul','add','sub'):
                        add((op,parent,axis))
                        if attempts>=search_budget:break
                    if attempts>=search_budget:break
        # A structural birth requires a NEW composite syntax, not a selected
        # preexisting primitive, and must win on train-only inner validation.
        novel=[n for k,n in nodes.items() if k not in old_set and depth(n['expr'])>=2]
        winner=min(novel,key=lambda r:(r['mse']+1e-10*depth(r['expr']),depth(r['expr']),token(r['expr']))) if novel else None
        win_loss=winner['mse'] if winner else float('inf')
        # A coefficient is attached only AFTER the field has selected the AST.
        # An actively born AST cannot displace previous Atlas knowledge on the
        # strength of a single favorable fold. Repeat the old-vs-new contest
        # over every observed fold; this is still inner observational selection,
        # NOT evidence of generalization to unseen worlds.
        crossfold_gains=[]
        if winner is not None:
            z_candidate=calc(winner['expr'],X)
            previous=list(old_set)
            for fold in range(5):
                if validation_style == 'CHRONOLOGICAL':
                    # Five disjoint future blocks, each fitted strictly before
                    # its first sample; no later measurements enter an earlier fit.
                    start = int(len(y) * (.50 + .10 * fold))
                    stop = int(len(y) * (.60 + .10 * fold)) if fold < 4 else len(y)
                    train = np.arange(len(y)) < start
                    val = (np.arange(len(y)) >= start) & (np.arange(len(y)) < stop)
                else:
                    val = np.arange(len(y)) % 5 == fold
                    train = ~val
                Atrain=np.column_stack((np.ones(int(train.sum())),X[train]))
                Aval=np.column_stack((np.ones(int(val.sum())),X[val]))
                w_null=np.linalg.lstsq(Atrain,y[train],rcond=None)[0]
                old_error=float(np.mean(np.square(Aval@w_null-y[val])))
                for old_token in previous:
                    with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
                        z_old=calc(to_tuple(json.loads(old_token)),X)
                    if not np.isfinite(z_old).all() or np.max(np.abs(z_old))>1e7:continue
                    w_old=model_fit(X[train],y[train],z_old[train])
                    old_error=min(old_error,float(np.mean(np.square(
                        model_predict(X[val],z_old[val],w_old)-y[val]))))
                w_new=model_fit(X[train],y[train],z_candidate[train])
                new_error=float(np.mean(np.square(
                    model_predict(X[val],z_candidate[val],w_new)-y[val])))
                crossfold_gains.append(float((old_error-new_error)/max(old_error,1e-13)))
        accepted=(winner is not None and baseline>max(1e-13,1e-8*float(np.var(y)))
                  and win_loss<=baseline*(1-min_validation_gain)
                  and len(crossfold_gains)==5
                  and all(g>=min_validation_gain for g in crossfold_gains))
        best=winner['expr'] if winner else ('axis',0)
        with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
            z=calc(best,X)
        coefficients=model_fit(X,y,z) if winner else np.zeros(X.shape[1]+2)
        bounds=[[float(np.min(X[:,i])-.05*np.ptp(X[:,i])),
                 float(np.max(X[:,i])+.05*np.ptp(X[:,i]))] for i in range(X.shape[1])]
        frozen={'schema':'atlas-genesis-neurostructural-birth/v1',
                'status':'FROZEN_NEURAL_STRUCTURE' if accepted else 'REJECTED_NO_INCREMENTAL_SUPPORT',
                'episode_id':str(episode_id), 'neural_enabled':bool(neural_enabled),
                'expression_ast':token(best) if winner else None,
                'new_ast_is_composition':bool(winner),
                'expression_depth':depth(best) if winner else None,
                'coefficients':coefficients.tolist() if winner else [],
                'domain_bounds':bounds,'input_arity':X.shape[1],
                'inner_validation_mse':win_loss if winner else None,
                'legacy_validation_mse':baseline,
                'observed_validation_gain':float((baseline-win_loss)/baseline) if winner and baseline>0 else None,
                'five_fold_legacy_preservation_gains':crossfold_gains,
                'all_folds_require_incremental_support':True,
                'validation_style':validation_style,
                'observations':len(y),'attempts_evaluated':attempts,
                'neural_graph_nodes':len(nodes),'neural_graph_edges':len(edges),
                'graph_pulses':activation_snapshots,
                'input_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                'response_sha256':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
                'no_pretrained_neural_weights':True,'future_targets_read':False,
                'world_attestation':False,'claim_fundamentally_new_math':False,
                'canonical_law_promotion':False}
        frozen['digest']=fingerprint(frozen)
        return frozen

    @staticmethod
    def predict_neural_structure(frozen: Mapping[str,Any], future_X: np.ndarray) -> np.ndarray:
        if frozen.get('digest')!=fingerprint({k:v for k,v in frozen.items() if k!='digest'}):
            raise ValueError('neural structure freeze modified')
        if frozen.get('schema')!='atlas-genesis-neurostructural-birth/v1' or frozen.get('status')!='FROZEN_NEURAL_STRUCTURE':
            raise ValueError('unaccepted or unknown neural structure')
        X=np.asarray(future_X,dtype=float)
        if X.ndim!=2 or X.shape[1]!=frozen['input_arity'] or not np.isfinite(X).all():
            raise ValueError('neural structure requires finite feature-only input')
        for i,(lo,hi) in enumerate(frozen['domain_bounds']):
            if np.any(X[:,i]<lo) or np.any(X[:,i]>hi):
                raise ValueError('neural structure outside observed domain')
        expr=to_tuple(json.loads(frozen['expression_ast']))
        with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
            z=calc(expr,X)
            if not np.isfinite(z).all():raise ValueError('undefined expression')
            result=model_predict(X,z,np.asarray(frozen['coefficients'],float))
        if not np.isfinite(result).all():raise ValueError('invalid model output')
        return result

    def remember_neural_structure(self, receipt: Mapping[str,Any]) -> Mapping[str,Any]:
        if receipt.get('digest')!=fingerprint({k:v for k,v in receipt.items() if k!='digest'}):
            raise ValueError('changed neural structure receipt')
        if receipt.get('schema')!='atlas-genesis-neurostructural-birth/v1':
            raise ValueError('non-neural structure not accepted')
        if not self.memory_enabled:return {'status':'MEMORYLESS_CONTROL'}
        history=self.state.setdefault('neurostructural_research_receipts',[])
        for old in history:
            if old['episode_id']==receipt['episode_id']:
                if old['digest']!=receipt['digest']:raise ValueError('conflicting neurostructure episode')
                return {'status':'ALREADY_RECORDED','count':len(history)}
        history.append(dict(receipt));self.save()
        return {'status':'RESEARCH_STRUCTURE_RECORDED','count':len(history),
                'memory_digest':self.state['digest'],'WORLD_attestation':False}


    @staticmethod
    def _fit_dynamic_order(X: np.ndarray, y: np.ndarray, order: int, *,
                           time_step: float, axis_units: list[str],
                           output_unit: str, coupling_budget: int = 0) -> dict[str, Any]:
        """Fit a mathematical state transition, with no neural weights."""
        n,d=X.shape;p=order
        xc=np.mean(X,axis=0);xs=np.maximum(np.std(X,axis=0),1e-8)
        yc=float(np.mean(y));ys=max(float(np.std(y)),1e-8)
        U=(X-xc)/xs;Y=(y-yc)/ys
        rows=[]
        for t in range(p,n):
            rows.append(np.r_[1.,U[t],Y[t-p:t][::-1],U[t-p:t][::-1].reshape(-1)])
        A=np.asarray(rows,float);b=Y[p:]
        # Birth finite state/input interaction edges from training innovations;
        # edges are NOT selected by examining held-out targets.
        from itertools import product
        couplings=[]
        if coupling_budget:
            null=np.linalg.lstsq(A,b,rcond=None)[0]
            residual=b-A@null
            proposals=[]
            for lag,axis in product(range(1,p+1),range(d)):
                feature=Y[p-lag:n-lag]*U[p:,axis]
                z=feature-np.mean(feature)
                signal=abs(float(z@residual))/max(float(np.linalg.norm(z)*np.linalg.norm(residual)),1e-12)
                proposals.append((signal,[lag,axis],feature))
            proposals.sort(key=lambda x:(-x[0],x[1]))
            chosen=proposals[:coupling_budget]
            couplings=[edge for _,edge,_ in chosen]
            if chosen:A=np.column_stack((A,*[f for _,_,f in chosen]))
        # Mild ridge numerical stabilization; intercept remains unregularized.
        ridge=1e-5
        diag=np.sqrt(ridge)*np.eye(A.shape[1]);diag[0,0]=0.
        weights=np.linalg.lstsq(np.vstack((A,diag)),
                                np.r_[b,np.zeros(A.shape[1])],rcond=None)[0]
        return {'tag':'learned_finite_delay_transition','order':p,'couplings':couplings,
                'coefficients':weights.tolist(),
                'input_center':xc.tolist(),'input_scale':xs.tolist(),
                'output_center':yc,'output_scale':ys,'time_step':float(time_step),
                'axis_units':axis_units,'output_unit':output_unit}

    def invent_observed_dynamic_law(self, X: np.ndarray, y: np.ndarray, *,
            episode_id: str, axis_ids: Iterable[str] | None = None,
            axis_units: Iterable[str] | None = None, output_unit: str = '1',
            time_step: float = 1., max_order: int = 6,
            minimum_forward_gain: float = .08,
            neural_enabled: bool = False, max_couplings: int = 2) -> Mapping[str,Any]:
        """Discover finite-delay state dimension from chronological observations.

        Rolling-origin contiguous forward validation. Selection is performed on
        those same validation folds; scores are DEVELOPMENT evidence only.
        Truly independent assessment requires freezing in a separate world.
        """
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as Math
        X=np.asarray(X,float); y=np.asarray(y,float)
        if (X.ndim!=2 or X.shape[1]<1 or y.shape!=(len(X),) or len(X)<160
                or not np.isfinite(X).all() or not np.isfinite(y).all()
                or type(max_order)!=int or not 1<=max_order<int(len(X)*.52)
                or type(max_couplings)!=int or max_couplings<0
                or not (0<=minimum_forward_gain<1) or
                not np.isfinite(time_step) or float(time_step)<=0 or
                not str(episode_id).strip()):
            raise ValueError('dynamic birth requires ordered finite temporal observations')
        d=X.shape[1];names=list(axis_ids) if axis_ids is not None else [f'positional_axis:{i}' for i in range(d)]
        units=list(axis_units) if axis_units is not None else ['1']*d
        if (len(names)!=d or len(set(names))!=d or not all(isinstance(x,str) and x for x in names)
                or len(units)!=d or not all(isinstance(x,str) and x for x in units)
                or not isinstance(output_unit,str) or not output_unit):
            raise ValueError('invalid dynamic dimensional/axis identities')
        # Neural exploratory activity is a PRIORITY hint, not a fitted law:
        # residual's delayed recurrent response suggests where to look first.
        A=np.column_stack((np.ones(len(y)),X))
        fit=np.linalg.lstsq(A,y,rcond=None)[0]
        innovation=y-A@fit
        pulse=[]
        for lag in range(1,max_order+1):
            a=innovation[lag:]; b=innovation[:-lag]
            den=np.linalg.norm(a)*np.linalg.norm(b)
            pulse.append(float((a@b)/den) if den>1e-14 else 0.)
        # Iterated tanh neural-style activity, with no scientific truth encoded
        # in its parameters. Existing Genesis graph is retained intact.
        neural=np.asarray(pulse)
        if neural_enabled:
            for _ in range(3):
                neural=np.tanh(.6*neural+.25*np.r_[neural[1:],neural[:1]])
        order_priority=sorted(range(1,max_order+1),
                              key=lambda k:(-abs(neural[k-1]),k)) if neural_enabled else list(range(1,max_order+1))
        # chronological validation: every fold trains ONLY on earlier time.
        # No shuffled-index CV allowed for processes with memory.
        origins=[int(len(y)*v) for v in (.52,.66,.80)]
        horizon=max(12,int(len(y)*.12))
        outcomes=[]
        for p in order_priority:
          for edge_budget in range(min(d*p,max_couplings)+1):
            fold_rows=[]
            for stop in origins:
                end=min(len(y),stop+horizon)
                T=self._fit_dynamic_order(X[:stop],y[:stop],p,time_step=time_step,
                    axis_units=units,output_unit=output_unit,coupling_budget=edge_budget)
                try:
                    pred=Math.execute_observed_dynamic_transition(X[stop:end],transition=T,
                        axis_ids=names,history_X=X[stop-p:stop],history_y=y[stop-p:stop])
                    mse=float(np.mean((y[stop:end]-pred)**2))
                except ValueError:
                    mse=float('inf')
                affine=np.linalg.lstsq(A[:stop],y[:stop],rcond=None)[0]
                base=float(np.mean((y[stop:end]-A[stop:end]@affine)**2))
                fold_rows.append({'train_end':stop,'validation_end':end,
                                  'recursive_mse':mse if math.isfinite(mse) else None,
                                  'memoryless_mse':base,'gain':float((base-mse)/max(base,1e-12)) if math.isfinite(mse) else -1e12,
                                  'validation_target_used_for_fit':False})
            score=float(np.mean([r['gain'] for r in fold_rows])) - .002*p-.007*edge_budget
            outcomes.append({'order':p,'coupling_budget':edge_budget,'score':score,'folds':fold_rows})
        winner=max(outcomes,key=lambda r:r['score'])
        accepted=winner['score']>=minimum_forward_gain and all(r['gain']>0 for r in winner['folds'])
        transition=self._fit_dynamic_order(X,y,winner['order'],time_step=time_step,
                   axis_units=units,output_unit=output_unit,
                   coupling_budget=winner['coupling_budget']) if accepted else None
        formal=Math.compile_observed_dynamic_transition(axis_ids=names,transition=transition) if accepted else None
        bounds=np.column_stack((X.min(axis=0),X.max(axis=0))).tolist()
        frozen={'schema':'atlas-genesis-observed-dynamic-law/v1',
                'status':'FROZEN_EMPIRICAL_SEMANTICS' if accepted else 'REJECTED_NO_INCREMENTAL_SUPPORT',
                'episode_id':episode_id,'operator_id':fingerprint({'transition':formal['digest']}) if accepted else None,
                'input_arity':d,'operator_arity':d+winner['order'],
                'axis_ids':names,'axis_arguments':list(range(d)),
                'axis_units':units,'output_unit':output_unit,
                'time_step':float(time_step),
                'transition':transition,'formal_semantic_receipt':formal,
                'domain_bounds':bounds if accepted else [],
                'control_coefficients':fit.tolist() if accepted else [],
                'selected_state_order':winner['order'],'selected_coupling_count':winner['coupling_budget'],
                'state_dimension':winner['order']*(d+1) if accepted else 0,
                'forward_validation':outcomes,'minimum_forward_gain':minimum_forward_gain,
                'neural_enabled':neural_enabled,'neural_lag_priorities':order_priority,
                'train_residual_autocorrelation':pulse,
                'observed_count':len(y),
                'observed_X_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                'observed_y_sha256':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
                'execution':'RECURSIVE_COORDINATE_STATE_TRANSITION_NOT_NEURAL_WEIGHTS',
                'future_responses_seen':False,'selection_biased_forward_score':True,
                'global_mathematical_novelty_claim':False,
                'independent_WORLD_attestation':False,'scientific_law_promotion':False}
        frozen['digest']=fingerprint(frozen)
        return frozen

    @staticmethod
    def predict_dynamic_semantic_operator(receipt: Mapping[str,Any], future_X: np.ndarray, *,
                  history_X: np.ndarray, history_y: np.ndarray,
                  future_axis_ids: Iterable[str] | None = None,
                  future_axis_units: Iterable[str] | None = None,
                  future_output_unit: str | None = None,
                  time_step: float | None = None,
                  memoryless_control: bool = False) -> np.ndarray:
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as Math
        AtlasGenesisBrain._validate_semantic_knowledge_receipt(receipt)
        if receipt['schema']!='atlas-genesis-observed-dynamic-law/v1':
            raise ValueError('not a dynamic law')
        X=np.asarray(future_X,float)
        if future_axis_ids is not None:
            ids=list(future_axis_ids)
            if len(ids)!=len(receipt['axis_ids']) or set(ids)!=set(receipt['axis_ids']):
                raise ValueError('unbound dynamic applicability axes')
            aligned=X[:,[ids.index(a) for a in receipt['axis_ids']]]
        else:
            aligned=X
        if aligned.ndim!=2 or aligned.shape[1]!=receipt['input_arity'] or not np.isfinite(aligned).all():
            raise ValueError('invalid dynamic applicability coordinates')
        bounds=np.asarray(receipt['domain_bounds'],float)
        margin=np.maximum((bounds[:,1]-bounds[:,0])*.15,1e-8)
        if np.any(aligned<bounds[:,0]-margin) or np.any(aligned>bounds[:,1]+margin):
            raise ValueError('dynamic transfer outside observed applicability envelope')
        if memoryless_control:
            if future_axis_ids is not None:
                names=list(future_axis_ids)
                if len(names)!=len(receipt['axis_ids']) or set(names)!=set(receipt['axis_ids']):
                    raise ValueError('unbound control axes')
                X=X[:,[names.index(a) for a in receipt['axis_ids']]]
            return np.column_stack((np.ones(len(X)),X)) @ np.asarray(receipt['control_coefficients'],float)
        return Math.execute_observed_dynamic_transition(X,transition=receipt['transition'],
            axis_ids=receipt['axis_ids'],history_X=history_X,history_y=history_y,
            future_axis_ids=list(future_axis_ids) if future_axis_ids is not None else None,
            future_axis_units=list(future_axis_units) if future_axis_units is not None else None,
            future_output_unit=future_output_unit,time_step=time_step)

    def freeze_dynamic_transfer(self, *, source_digest: str, episode_id: str,
                 future_X: np.ndarray, history_X: np.ndarray, history_y: np.ndarray,
                 future_axis_ids: Iterable[str] | None = None,
                 future_axis_units: Iterable[str] | None = None,
                 future_output_unit: str | None = None,
                 time_step: float | None = None) -> Mapping[str, Any]:
        if not self.memory_enabled:raise ValueError('persistent mathematical memory required')
        sources=[r for r in self.state.get('semantic_operator_research_receipts',())
                 if r['digest']==source_digest and r['schema']=='atlas-genesis-observed-dynamic-law/v1']
        if len(sources)!=1 or not str(episode_id).strip():
            raise ValueError('absent dynamic source or episode id')
        if (future_axis_ids is None or future_axis_units is None or
                future_output_unit is None or time_step is None):
            raise ValueError('dynamic world transfer requires declared axes, units and time step')
        born=sources[0];X=np.asarray(future_X,float)
        kwargs=dict(history_X=np.asarray(history_X,float),history_y=np.asarray(history_y,float),
                    future_axis_ids=future_axis_ids,future_axis_units=future_axis_units,
                    future_output_unit=future_output_unit,time_step=time_step)
        pred=self.predict_dynamic_semantic_operator(born,X,**kwargs)
        control=self.predict_dynamic_semantic_operator(born,X,memoryless_control=True,**kwargs)
        row={'schema':'atlas-genesis-semantic-transfer-freeze/v1','episode_id':episode_id,
             'source_digest':source_digest,'source_operator_id':born['operator_id'],
             'law_kind':'OBSERVED_DYNAMIC_STATE_TRANSITION',
             'input_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
             'initial_state_sha256':fingerprint({'history_X':np.asarray(history_X,float).tolist(),
                                                'history_y':np.asarray(history_y,float).tolist()}),
             'future_axis_ids':list(future_axis_ids) if future_axis_ids is not None else born['axis_ids'],
             'future_axis_units':list(future_axis_units) if future_axis_units is not None else born['axis_units'],
             'time_step':float(time_step) if time_step is not None else born['time_step'],
             'predictions':pred.tolist(),'affine_control_predictions':control.tolist(),
             'future_responses_seen':False,'independent_WORLD_attestation':False}
        row['digest']=fingerprint(row)
        pending=self.state.setdefault('semantic_transfer_freezes',[])
        for r in pending:
            if r['episode_id']==episode_id:
                if r['digest']!=row['digest']:raise ValueError('transfer episode conflict')
                return dict(r)
        pending.append(row);self.save()
        return row

    def invent_observational_computation_rule(self, X: np.ndarray, y: np.ndarray, *,
                                             episode_id: str,
                                             axis_ids: Iterable[str] | None = None,
                                             search_budget: int = 24,
                                             depth_budget: int = 2,
                                             minimum_fold_gain: float = .05,
                                             neural_enabled: bool = False,
                                             validation_style: str = "INTERLEAVED") -> Mapping[str, Any]:
        """Birth a finite rule topology and its numerical semantics from data.

        Gates and branch count are not preloaded as candidate formulas. Neural
        recurrent dynamics propose search priorities; space executes the rule.
        A separate complete fold search is performed for every holdout fold.
        """
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as Math
        X=np.asarray(X,float);y=np.asarray(y,float)
        if (X.ndim!=2 or X.shape[1]<2 or len(X)<150 or y.shape!=(len(X),)
                or not np.isfinite(X).all() or not np.isfinite(y).all()
                or search_budget<1 or depth_budget<1 or depth_budget>6
                or not 0<=minimum_fold_gain<1 or not str(episode_id).strip()):
            raise ValueError('invalid data, finite budget or episode for computation-rule birth')
        names=list(axis_ids) if axis_ids is not None else [f'positional_axis:{j}' for j in range(X.shape[1])]
        if len(names)!=X.shape[1] or len(set(names))!=len(names) or not all(isinstance(i,str) and i for i in names):
            raise ValueError('rule requires unique axis identities')
        if validation_style == "CHRONOLOGICAL":
            # Chronological forward-only validation: no later measurements
            # influence program selection for an earlier validation segment.
            windows = []
            for fraction in (0.55, 0.70, 0.85):
                cut = int(len(X) * fraction)
                end = min(len(X), cut + max(8, int(len(X) * 0.15)))
                t = np.arange(len(X)) < cut
                v = (np.arange(len(X)) >= cut) & (np.arange(len(X)) < end)
                windows.append((t, v))
        elif validation_style == "INTERLEAVED":
            windows = [(np.arange(len(X)) % 5 != fold,
                        np.arange(len(X)) % 5 == fold) for fold in range(5)]
        else:
            raise ValueError("unknown observational program validation style")
        fold_gains=[]; folds=[]
        for fold, (t, v) in enumerate(windows):
            ct,rt,_=_semantic_geometry(X[t])
            program,stats=_born_program_fit(X[t],y[t],ct,rt,search_budget=search_budget,
                                            depth_budget=depth_budget,neural_enabled=neural_enabled)
            baseline=model_fit(X[t],y[t],np.zeros(sum(t)))[:-1]
            bpred=np.column_stack([np.ones(sum(v)),X[v]])@baseline
            base=float(np.mean((y[v]-bpred)**2))
            if program['tag']=='conditional':
                pred=Math.execute_observational_program(X[v],program=program,centers=ct,radii=rt)
                loss=float(np.mean((y[v]-pred)**2))
            else:loss=base
            fold_gains.append((base-loss)/max(base,1e-13))
            folds.append({'fold':fold,'program_branch_count':stats['born_branches'],
                          'affine_mse':base,'program_mse':loss})
        ct,rt,bounds=_semantic_geometry(X)
        program,stats=_born_program_fit(X,y,ct,rt,search_budget=search_budget,
                                        depth_budget=depth_budget,neural_enabled=neural_enabled)
        accepted=(program['tag']=='conditional' and all(g>=minimum_fold_gain for g in fold_gains))
        formal=(Math.compile_observational_program(axis_ids=names,program=program)
                if program['tag']=='conditional' else None)
        base=np.linalg.lstsq(np.column_stack([np.ones(len(X)),X]),y,rcond=None)[0]
        receipt={'schema':'atlas-genesis-observed-computation-rule/v1',
                 'status':'FROZEN_EMPIRICAL_SEMANTICS' if accepted else 'REJECTED_NO_INCREMENTAL_SUPPORT',
                 'episode_id':episode_id, 'operator_id':fingerprint({'program':formal['digest']}) if accepted else None,
                 'axis_ids':names,'input_arity':X.shape[1],
                 'operator_arity':formal['operator_arity'] if formal else None,
                 'axis_arguments':formal['axis_arguments'] if formal else [],
                 'centers':ct if accepted else [],'radii':rt if accepted else [],
                 'domain_bounds':bounds if accepted else [],
                 'affine_coefficients':base.tolist() if accepted else [],
                 'program':program if accepted else None,
                 'formal_semantic_receipt':formal if accepted else None,
                 'crossfold_incremental_gains':fold_gains,'folds':folds,
                 'minimum_incremental_gain':minimum_fold_gain,
                 'neural_enabled':bool(neural_enabled),
                 'program_search':stats,'observed_count':len(y),
                 'observed_X_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                 'observed_y_sha256':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
                 'execution':'EXPLICIT_COORDINATE_SPACE_NOT_NEURAL_WEIGHTS',
                 'algorithm_structure_born_from_observations':bool(accepted),
                 'global_mathematical_novelty_claim':False,
                 'independent_WORLD_attestation':False,
                 'scientific_law_promotion':False,'future_responses_seen':False}
        if validation_style != "INTERLEAVED":
            receipt["validation_design"] = validation_style
        receipt['digest']=fingerprint(receipt)
        return receipt

    def invent_neural_semantic_operator(self, X: np.ndarray, y: np.ndarray, *,
                                       episode_id: str, search_budget: int = 48,
                                       min_validation_gain: float = 0.03,
                                       legacy_programs: Iterable[tuple] = (),
                                       neural_enabled: bool = False,
                                       axis_ids: Iterable[str] | None = None) -> dict[str, Any]:
        """Discover *k-ary* numerical semantics in Atlas' explicit axis space.

        Existing recurrent message passing prioritizes residual-conditioned
        axis hyperedges; coefficients are produced by numerical linear algebra,
        not neurons. The fair finite search has no permanent arity ceiling.
        Training-only graph pulses never access future-world responses.
        This births an Atlas-native empirical operator, NOT a new theorem.
        """
        X=np.asarray(X,float); y=np.asarray(y,float)
        if (X.ndim!=2 or X.shape[1]<3 or len(y)<75 or y.shape!=(len(X),)
                or not np.isfinite(X).all() or not np.isfinite(y).all()):
            raise ValueError('k-ary birth requires >=75 finite observations and >=3 axes')
        if not str(episode_id).strip() or search_budget<1 or not 0<=min_validation_gain<1:
            raise ValueError('invalid semantic invention episode or budget')
        m=X.shape[1]
        axis_names=tuple(str(a) for a in (axis_ids if axis_ids is not None else
                                          (f'positional_axis:{j}' for j in range(m))))
        if len(axis_names)!=m or len(set(axis_names))!=m or not all(axis_names):
            raise ValueError('semantic operator needs distinct named axis identities')
        v=np.arange(len(y))%5==0; t=~v
        centers,radii,bounds=_semantic_geometry(X[t])
        base_t=np.column_stack([np.ones(int(t.sum())),X[t]])
        base_v=np.column_stack([np.ones(int(v.sum())),X[v]])
        null=np.linalg.lstsq(base_t,y[t],rcond=None)[0]
        residual=y[t]-base_t@null
        old=tuple(to_tuple(p) for p in legacy_programs)
        baseline=float(np.mean((base_v@null-y[v])**2))
        for expr in old:
            try:
                with np.errstate(over='ignore',divide='ignore',invalid='ignore'):
                    z=calc(expr,X)
                if not np.isfinite(z).all() or np.max(np.abs(z))>1e8:continue
                w=model_fit(X[t],y[t],z[t])
                baseline=min(baseline,float(np.mean((model_predict(X[v],z[v],w)-y[v])**2)))
            except (ValueError,FloatingPointError,np.linalg.LinAlgError):continue
        # A finite fair tranche of all finite arities >=3, rather than a table
        # of predeclared functions or a pairwise-only tensor. The budget limits
        # work, not the definition of the mathematical operator.
        arity_streams=(combinations(range(m),k) for k in range(3,m+1))
        candidates=list(islice((axes for wave in zip_longest(*arity_streams)
                                for axes in wave if axes is not None),
                               max(4,4*search_budget)))
        if not candidates:raise ValueError('empty k-ary candidate space')
        # Every candidate receives the same observed residual score in the
        # graph-enabled and graph-disabled controls; only the neural ordering
        # changes. Nothing is fitted or evaluated on a future world here.
        axis_u=[]
        for j in range(m):
            z=X[t,j]-float(np.mean(X[t,j]))
            denom=float(np.linalg.norm(residual)*np.linalg.norm(z))
            axis_u.append(abs(float(residual@z))/denom if denom>1e-14 else 0.)
        candidate_u=[]
        for axes in candidates:
            z=_semantic_coordinate(X[t],axes,centers,radii)
            projection=z-base_t@np.linalg.lstsq(base_t,z,rcond=None)[0]
            den=float(np.linalg.norm(residual)*np.linalg.norm(projection))
            candidate_u.append(abs(float(residual@projection))/den if den>1e-14 else 0.)
        # Positive/negative prequential transfer outcomes form a signed,
        # evidence-limited PRIOR over *axis structures*. Prior evidence cannot
        # change a learned operation's meaning or bypass fresh fold support.
        priors={}
        outcomes=self.state.get('semantic_transfer_outcomes',()) if self.memory_enabled else ()
        for source in self.state.get('semantic_operator_research_receipts',()) if self.memory_enabled else ():
            if (source.get('status')!='FROZEN_EMPIRICAL_SEMANTICS'
                    or len(source.get('axis_ids',()))!=m):continue
            source_axes=tuple(source['axis_ids'][i] for i in source['axis_arguments'])
            if not all(a in axis_names for a in source_axes):continue
            identity=tuple(sorted(axis_names.index(a) for a in source_axes))
            evidence=[r for r in outcomes if r.get('source_digest')==source['digest']]
            positive=sum(r['outcome']=='POSITIVE' for r in evidence)
            negative=sum(r['outcome']=='NEGATIVE' for r in evidence)
            priors[identity]=(positive-negative)/(1+positive+negative)
        n=m+len(candidates)
        rows=[];cols=[]
        for i,axes in enumerate(candidates):
            for j in axes:
                rows.extend((j,m+i));cols.extend((m+i,j))
        graph=sparse.coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(n,n)).tocsr()
        degree=np.asarray(graph.sum(axis=1)).ravel()
        inv=np.divide(1.,np.sqrt(degree),out=np.zeros(n),where=degree>0)
        graph=sparse.diags(inv)@graph@sparse.diags(inv)
        pulse=np.zeros(n)
        if neural_enabled:
            impetus=np.asarray(axis_u+candidate_u,float)
            for _ in range(4):pulse=np.tanh(.2*pulse+graph@pulse+.45*impetus)
            ordered=sorted(range(len(candidates)),key=lambda i:(-float(pulse[m+i])-0.10*priors.get(candidates[i],0.),-candidate_u[i],candidates[i]))
        else:
            ordered=list(range(len(candidates)))
        attempts=[]
        for i in ordered[:search_budget]:
            axes=candidates[i]
            try:
                coefficients=_semantic_coefficients(X[t],y[t],axes,centers,radii)
                prediction=_semantic_eval(X[v],axes,centers,radii,coefficients.tolist())
                if not np.isfinite(prediction).all():continue
                mse=float(np.mean((prediction-y[v])**2))
                if not math.isfinite(mse):continue
                attempts.append({'axes':list(axes),'arity':len(axes),'mse':mse,
                                 'train_residual_cue':float(candidate_u[i]),
                                 'neural_activity':float(pulse[m+i])})
            except (ValueError,np.linalg.LinAlgError,FloatingPointError):continue
        winner=min(attempts,key=lambda r:(r['mse'],r['arity'],r['axes'])) if attempts else None
        gains=[]
        if winner is not None:
            axes=tuple(winner['axes'])
            for fold in range(5):
                vv=np.arange(len(y))%5==fold; tt=~vv
                ct,rd,_=_semantic_geometry(X[tt])
                z=_semantic_coordinate(X,axes,ct,rd)
                B_t=np.column_stack([np.ones(int(tt.sum())),X[tt]])
                B_v=np.column_stack([np.ones(int(vv.sum())),X[vv]])
                w0=np.linalg.lstsq(B_t,y[tt],rcond=None)[0]
                b=float(np.mean((B_v@w0-y[vv])**2))
                for expr in old:
                    try:
                        with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
                            prev=calc(expr,X)
                        if not np.isfinite(prev).all() or np.max(np.abs(prev))>1e8:continue
                        w_old=model_fit(X[tt],y[tt],prev[tt])
                        b=min(b,float(np.mean((model_predict(X[vv],prev[vv],w_old)-y[vv])**2)))
                    except (ValueError,np.linalg.LinAlgError,FloatingPointError):continue
                w=_semantic_coefficients(X[tt],y[tt],axes,ct,rd)
                loss=float(np.mean((_semantic_eval(X[vv],axes,ct,rd,w.tolist())-y[vv])**2))
                gains.append(float((b-loss)/max(b,1e-13)))
        accepted=(winner is not None and baseline>max(1e-13,1e-8*float(np.var(y)))
                  and winner['mse']<=baseline*(1-min_validation_gain)
                  and len(gains)==5 and all(g>=min_validation_gain for g in gains))
        frozen={'schema':'atlas-genesis-explicit-semantic-operation/v1',
                'status':'FROZEN_EMPIRICAL_SEMANTICS' if accepted else 'REJECTED_NO_INCREMENTAL_SUPPORT',
                'episode_id':str(episode_id),'operator_id':None,
                'semantics':{'carrier':'REAL_COORDINATE_SPACE','codomain':'REAL',
                    'definition':'affine(X) + theta * product_i(T_1((X[axis_i]-center_i)/radius_i))',
                    'tensor_basis':'CHEBYSHEV_FIRST_ORDER_TENSOR_INTERACTION',
                    'domain_guard':'OBSERVED_HYPERRECTANGLE',
                    'formal_novelty':'EMPIRICALLY_BORN_OPERATOR_IN_KNOWN_MATHEMATICS'},
                'input_arity':m,'axis_ids':list(axis_names),
                'operator_arity':winner['arity'] if winner else None,
                'axis_arguments':winner['axes'] if winner else [],
                'centers':[],'radii':[],'domain_bounds':[],
                'coefficients':[],'crossfold_incremental_gains':gains,
                'minimum_incremental_gain':float(min_validation_gain),
                'inner_validation_mse':winner['mse'] if winner else None,
                'legacy_validation_mse':baseline,
                'observed_count':len(y),'candidates_considered':len(candidates),
                'candidates_evaluated':len(attempts),
                'neural_enabled':bool(neural_enabled),
                'neural_graph_nodes':n,'neural_graph_edges':len(rows)//2,
                'chosen_neural_pulse':winner['neural_activity'] if winner else None,
                'prior_transfer_axis_structures':len(priors),
                'prior_transfer_guidance':'SIGNED_RANK_ONLY_NEVER_LAW_PROMOTION',
                'search_is_finite_not_arity_bounded':True,
                'weights_store_semantics':False,
                'independent_WORLD_attestation':False,'scientific_law_promotion':False,
                'novel_to_global_mathematics':False,'future_y_seen':False,
                'observed_X_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
                'observed_y_sha256':sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest()}
        if accepted:
            centers,radii,bounds=_semantic_geometry(X)
            coeff=_semantic_coefficients(X,y,tuple(winner['axes']),centers,radii)
            frozen.update(centers=centers,radii=radii,domain_bounds=bounds,coefficients=coeff.tolist())
            from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
            formal=OperatorLanguageBirthEngine.synthesize_tensor_coordinate_semantics(
                axis_ids=axis_names,axis_arguments=winner['axes'])
            frozen['formal_semantic_receipt']=formal
            frozen['operator_id']=fingerprint({'semantic_digest':formal['digest']})
        frozen['digest']=fingerprint(frozen)
        return frozen

    @staticmethod
    def predict_semantic_operator(frozen: Mapping[str,Any], X: np.ndarray, *,
                                  affine_only: bool = False,
                                  axis_ids: Iterable[str] | None = None) -> np.ndarray:
        if frozen.get('digest')!=fingerprint({k:v for k,v in frozen.items() if k!='digest'}):
            raise ValueError('tampered semantic operator')
        if frozen.get('schema') not in ('atlas-genesis-explicit-semantic-operation/v1', 'atlas-genesis-observed-computation-rule/v1') or frozen.get('status')!='FROZEN_EMPIRICAL_SEMANTICS':
            raise ValueError('unvalidated semantic operator')
        X=np.asarray(X,float)
        if X.ndim!=2 or X.shape[1]!=frozen['input_arity'] or not np.isfinite(X).all():
            raise ValueError('semantic operator feature-only input mismatch')
        if axis_ids is not None:
            observed_ids=tuple(str(a) for a in axis_ids)
            canonical=tuple(frozen['axis_ids'])
            if len(observed_ids)!=len(canonical) or set(observed_ids)!=set(canonical):
                raise ValueError('unaligned semantic axes in transfer world')
            X=X[:,[observed_ids.index(a) for a in canonical]]
        for j,(lo,hi) in enumerate(frozen['domain_bounds']):
            if np.any(X[:,j]<lo) or np.any(X[:,j]>hi):
                raise ValueError('transfer outside learned operator applicability domain')
        if frozen['schema']=='atlas-genesis-observed-computation-rule/v1':
            from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine as Math
            AtlasGenesisBrain._validate_semantic_knowledge_receipt(frozen)
            if affine_only:
                return np.column_stack([np.ones(len(X)),X]) @ np.asarray(frozen['affine_coefficients'],float)
            return Math.execute_observational_program(X,program=frozen['program'],
                                                       centers=frozen['centers'],radii=frozen['radii'])
        weights=np.asarray(frozen['coefficients'],float)
        if affine_only:
            pred=np.column_stack([np.ones(len(X)),X])@weights[:-1]
        else:
            pred=_semantic_eval(X,tuple(frozen['axis_arguments']),frozen['centers'],
                               frozen['radii'],weights.tolist())
        if not np.isfinite(pred).all():raise ValueError('undefined semantic operator prediction')
        return pred

    def remember_semantic_operator(self, receipt: Mapping[str,Any]) -> Mapping[str,Any]:
        if receipt.get('digest')!=fingerprint({k:v for k,v in receipt.items() if k!='digest'}):
            raise ValueError('semantic operator receipt altered')
        if receipt.get('schema') not in ('atlas-genesis-explicit-semantic-operation/v1', 'atlas-genesis-observed-computation-rule/v1', 'atlas-genesis-observed-dynamic-law/v1'):
            raise ValueError('invalid semantics receipt')
        if not self.memory_enabled:return {'status':'MEMORYLESS_CONTROL'}
        rows=self.state.setdefault('semantic_operator_research_receipts',[])
        for old in rows:
            if old['episode_id']==receipt['episode_id']:
                if old['digest']!=receipt['digest']:raise ValueError('conflicting semantic birth episode')
                return {'status':'ALREADY_RECORDED','count':len(rows)}
        rows.append(dict(receipt));self.save()
        return {'status':'SEMANTICS_RECORDED','count':len(rows),'memory_digest':self.state['digest']}

    @staticmethod
    def portable_neural_ast(receipt: Mapping[str, Any]) -> Mapping[str, Any]:
        """Retain executable AST semantics, never the ephemeral neural graph.

        This is a mathematical research hypothesis, not a physical law.
        No learned neural weights, impulses, junctions or raw observations travel.
        """
        if (receipt.get('schema') != 'atlas-genesis-neurostructural-birth/v1'
                or receipt.get('status') != 'FROZEN_NEURAL_STRUCTURE'
                or receipt.get('digest') != fingerprint({k:v for k,v in receipt.items() if k!='digest'})):
            raise ValueError('unverified neural AST cannot enter mathematical knowledge')
        keys = ('schema', 'status', 'episode_id', 'expression_ast',
                'coefficients', 'domain_bounds', 'input_arity', 'validation_style',
                'no_pretrained_neural_weights', 'future_targets_read',
                'world_attestation', 'claim_fundamentally_new_math',
                'canonical_law_promotion')
        portable = {k: receipt[k] for k in keys if k in receipt}
        portable['source_research_receipt_digest'] = receipt['digest']
        portable['portable_semantics_only'] = True
        portable['digest'] = fingerprint(portable)
        return portable

    def export_semantic_knowledge_snapshot(self) -> Mapping[str, Any]:
        """Export executable mathematical knowledge WITHOUT neural training state.

        The archived empirical receipts have numeric coefficients and typed
        operator definitions. No learned graph weights, nodes, junctions,
        candidate activations, raw observations or pending world answers travel.
        The snapshot is research-local evidence, never a promoted physical law.
        """
        from source.organs.foundation.schema import digest_payload
        operators = [dict(r) for r in self.state.get('semantic_operator_research_receipts', ())
                     if r.get('status') == 'FROZEN_EMPIRICAL_SEMANTICS']
        for receipt in operators:
            self._validate_semantic_knowledge_receipt(receipt)
        sources = {r['digest'] for r in operators}
        evidence = [dict(r) for r in self.state.get('semantic_transfer_outcomes', ())
                    if r.get('source_digest') in sources]
        for row in evidence:
            if row.get('digest') != fingerprint({k:v for k,v in row.items() if k != 'digest'}):
                raise ValueError('tampered semantic transfer evidence')
        empirical = [dict(row) for row in self.state.get('born_operator_research_receipts', ())
                     if row.get('status') == 'FROZEN_RESEARCH_LOCAL_OPERATOR']
        for receipt in empirical:
            if (receipt.get('schema') != 'atlas-genesis-empirical-operation/v1'
                    or receipt.get('digest') != fingerprint({k:v for k,v in receipt.items() if k!='digest'})):
                raise ValueError('invalid research-local empirical operator')
        neural_ast = [self.portable_neural_ast(row)
                      for row in self.state.get('neurostructural_research_receipts', ())
                      if row.get('status') == 'FROZEN_NEURAL_STRUCTURE']
        snapshot = {'schema': 'atlas-genesis-portable-semantic-knowledge/v1',
                    'source_state_digest': self.state['digest'],
                    'operators': operators, 'empirical_research_operators': empirical,
                    'neural_ast_research_operators': neural_ast,
                    'signed_transfer_evidence': evidence,
                    'neural_parameters': None, 'neural_graph': None,
                    'raw_observations': None, 'pending_target_responses': None,
                    'external_world_attestation': False,
                    'scientific_law_promotion': False}
        snapshot['digest'] = fingerprint(snapshot)
        return snapshot

    @staticmethod
    def _validate_semantic_knowledge_receipt(receipt: Mapping[str, Any]) -> None:
        """Use the original mathematical compiler to check portable semantics."""
        from source.organs.mathematics.mathematical_invention import OperatorLanguageBirthEngine
        if (receipt.get('schema') not in ('atlas-genesis-explicit-semantic-operation/v1', 'atlas-genesis-observed-computation-rule/v1', 'atlas-genesis-observed-dynamic-law/v1')
                or receipt.get('status') != 'FROZEN_EMPIRICAL_SEMANTICS'
                or receipt.get('digest') != fingerprint({k:v for k,v in receipt.items() if k != 'digest'})):
            raise ValueError('invalid or altered portable semantic operator')
        if receipt['schema'] == 'atlas-genesis-observed-dynamic-law/v1':
            expected = OperatorLanguageBirthEngine.compile_observed_dynamic_transition(
                axis_ids=receipt['axis_ids'],transition=receipt['transition'])
            if (receipt.get('formal_semantic_receipt') != expected
                    or receipt.get('input_arity') != expected['input_arity']
                    or receipt.get('state_dimension') != expected['state_dimension']
                    or len(receipt.get('control_coefficients',())) != expected['input_arity']+1
                    or len(receipt.get('domain_bounds',())) != expected['input_arity']
                    or not np.isfinite(np.asarray(receipt['control_coefficients'],float)).all()):
                raise ValueError('dynamic semantics do not match frozen mathematical definition')
            return
        if receipt['schema'] == 'atlas-genesis-observed-computation-rule/v1':
            expected = OperatorLanguageBirthEngine.compile_observational_program(
                axis_ids=receipt['axis_ids'], program=receipt['program'])
            if (receipt.get('formal_semantic_receipt') != expected
                    or receipt['input_arity'] != len(receipt['axis_ids'])
                    or receipt['operator_arity'] != expected['operator_arity']
                    or receipt['axis_arguments'] != expected['axis_arguments']
                    or len(receipt['affine_coefficients']) != receipt['input_arity']+1
                    or len(receipt['centers']) != receipt['input_arity']
                    or len(receipt['radii']) != receipt['input_arity']
                    or len(receipt['domain_bounds']) != receipt['input_arity']
                    or any(float(r)<=0 for r in receipt['radii'])
                    or not all(np.isfinite(np.asarray(receipt[k],float)).all()
                               for k in ('affine_coefficients','centers','radii','domain_bounds'))):
                raise ValueError('portable learned program has inconsistent executable meaning')
            return
        names = receipt['axis_ids']; axes = receipt['axis_arguments']
        expected = OperatorLanguageBirthEngine.synthesize_tensor_coordinate_semantics(
            axis_ids=names, axis_arguments=axes)
        if (receipt.get('formal_semantic_receipt') != expected
                or int(receipt['input_arity']) != len(names)
                or int(receipt['operator_arity']) != len(axes)
                or len(receipt['coefficients']) != len(names) + 2):
            raise ValueError('portable semantic receipt has inconsistent formal executable meaning')
        for name in ('centers', 'radii', 'coefficients'):
            if not np.isfinite(np.asarray(receipt[name],float)).all():
                raise ValueError('nonfinite portable mathematical semantics')

    def restore_semantic_knowledge_snapshot(self, snapshot: Mapping[str, Any]) -> Mapping[str, Any]:
        """Install ONLY mathematics into an entirely blank Genesis instance.

        This never resets/destroys a live brain. The caller must initialize a
        separate empty persistent state; learned neural junctions are forbidden.
        """
        if not self.memory_enabled or self.state != self._blank():
            raise ValueError('semantic restoration requires a fresh blank persistent Genesis state')
        if (snapshot.get('schema') != 'atlas-genesis-portable-semantic-knowledge/v1'
                or snapshot.get('digest') != fingerprint({k:v for k,v in snapshot.items() if k != 'digest'})
                or snapshot.get('neural_parameters', 'INVALID') is not None
                or snapshot.get('neural_graph', 'INVALID') is not None
                or snapshot.get('raw_observations', 'INVALID') is not None
                or snapshot.get('pending_target_responses', 'INVALID') is not None):
            raise ValueError('invalid portable semantic snapshot')
        operators = list(snapshot.get('operators', ()))
        empirical = list(snapshot.get('empirical_research_operators', ()))
        neural_ast = list(snapshot.get('neural_ast_research_operators', ()))
        if (not operators and not empirical and not neural_ast) or len({r['digest'] for r in operators}) != len(operators):
            raise ValueError('no unique mathematical operators to restore')
        if len({r.get('digest') for r in empirical}) != len(empirical):
            raise ValueError('duplicate empirical mathematical operators')
        if len({r.get('episode_id') for r in neural_ast}) != len(neural_ast):
            raise ValueError('conflicting portable neural AST episodes')
        for receipt in neural_ast:
            if (receipt.get('schema') != 'atlas-genesis-neurostructural-birth/v1'
                    or receipt.get('status') != 'FROZEN_NEURAL_STRUCTURE'
                    or receipt.get('portable_semantics_only') is not True
                    or receipt.get('digest') != fingerprint({k:v for k,v in receipt.items() if k!='digest'})
                    or not receipt.get('source_research_receipt_digest')
                    or not receipt.get('expression_ast')
                    or receipt.get('world_attestation') is not False
                    or receipt.get('canonical_law_promotion') is not False
                    or 'graph_pulses' in receipt or 'neural_graph_nodes' in receipt):
                raise ValueError('tampered or unportable neural AST semantics')
            lohi = np.asarray(receipt.get('domain_bounds', ()), float)
            if (lohi.shape != (receipt.get('input_arity'), 2)
                    or not np.isfinite(lohi).all() or np.any(lohi[:,1] < lohi[:,0])):
                raise ValueError('neural AST invalid domain')
            self.predict_neural_structure(receipt, np.mean(lohi,axis=1)[None,:])
        for receipt in empirical:
            if (receipt.get('schema') != 'atlas-genesis-empirical-operation/v1'
                    or receipt.get('status') != 'FROZEN_RESEARCH_LOCAL_OPERATOR'
                    or receipt.get('digest') != fingerprint({k:v for k,v in receipt.items() if k!='digest'})):
                raise ValueError('tampered or unsupported empirical mathematical operator')
        if len({r['episode_id'] for r in operators}) != len(operators):
            raise ValueError('conflicting semantic episode identities')
        for receipt in operators:
            self._validate_semantic_knowledge_receipt(receipt)
        sources = {r['digest'] for r in operators}
        evidence = list(snapshot.get('signed_transfer_evidence', ()))
        for row in evidence:
            if (row.get('source_digest') not in sources
                    or row.get('digest') != fingerprint({k:v for k,v in row.items() if k != 'digest'})):
                raise ValueError('invalid portable semantic evidence')
        self.state['semantic_operator_research_receipts'] = operators
        self.state['born_operator_research_receipts'] = empirical
        self.state['neurostructural_research_receipts'] = neural_ast
        self.state['semantic_transfer_outcomes'] = evidence
        self.save()
        return {'schema':'atlas-genesis-semantic-restoration/v1',
                'operator_count':len(operators), 'empirical_research_operator_count':len(empirical),
                'portable_neural_ast_count':len(neural_ast),
                'evidence_count':len(evidence),
                'neural_nodes':len(self.state['nodes']),
                'neural_junctions':len(self.state['junctions']),
                'neural_training_replayed':False,
                'knowledge_snapshot_digest':snapshot['digest'],
                'restored_state_digest':self.state['digest']}

    def predict_from_semantic_knowledge(self, *, source_digest: str,
                                        future_X: np.ndarray,
                                        future_axis_ids: Iterable[str] | None = None) -> np.ndarray:
        """Pure mathematical recall by external memory identity, not a neural fit."""
        operators = [r for r in self.state.get('semantic_operator_research_receipts', ())
                     if r['digest'] == source_digest and r['status'] == 'FROZEN_EMPIRICAL_SEMANTICS'
                     and r['schema'] != 'atlas-genesis-observed-dynamic-law/v1']
        if len(operators) != 1:
            raise ValueError('semantic operator absent from external mathematical knowledge')
        self._validate_semantic_knowledge_receipt(operators[0])
        return self.predict_semantic_operator(operators[0], future_X, axis_ids=future_axis_ids)

    def freeze_semantic_transfer(self, *, source_digest: str, episode_id: str,
                                 future_X: np.ndarray,
                                 future_axis_ids: Iterable[str] | None = None) -> Mapping[str,Any]:
        """Freeze predictions in an unfamiliar world BEFORE responses exist."""
        if not self.memory_enabled:raise ValueError('transfer needs persistent semantic memory')
        sources=[r for r in self.state.get('semantic_operator_research_receipts',())
                 if r['digest']==source_digest and r['status']=='FROZEN_EMPIRICAL_SEMANTICS'
                 and r['schema'] != 'atlas-genesis-observed-dynamic-law/v1']
        if not sources:raise ValueError('unknown or unsupported source semantics')
        X=np.asarray(future_X,float)
        born=sources[0]
        ids=list(future_axis_ids) if future_axis_ids is not None else None
        pred=self.predict_semantic_operator(born,X,axis_ids=ids)
        affine=self.predict_semantic_operator(born,X,affine_only=True,axis_ids=ids)
        row={'schema':'atlas-genesis-semantic-transfer-freeze/v1','episode_id':str(episode_id),
             'source_digest':source_digest,'source_operator_id':born['operator_id'],
             'input_sha256':sha256(np.ascontiguousarray(X,dtype='<f8').tobytes()).hexdigest(),
             'future_axis_ids':ids if ids is not None else born['axis_ids'],
             'axis_binding':'EXPLICIT_ID_MAPPING' if ids is not None else 'POSITIONAL_ASSUMPTION',
             'predictions':pred.tolist(),'affine_control_predictions':affine.tolist(),
             'future_responses_seen':False,'independent_WORLD_attestation':False}
        if not str(episode_id).strip() or len(pred)<1:raise ValueError('invalid transfer episode')
        row['digest']=fingerprint(row)
        pending=self.state.setdefault('semantic_transfer_freezes',[])
        for r in pending:
            if r['episode_id']==episode_id:
                if r['digest']!=row['digest']:raise ValueError('transfer episode conflict')
                return dict(r)
        pending.append(row);self.save()
        return row

    def receive_semantic_transfer_targets(self, *, freeze_digest: str,
                                          target_y: np.ndarray) -> Mapping[str,Any]:
        """Append signed positive/negative evidence after precommitted freeze."""
        pending=[r for r in self.state.get('semantic_transfer_freezes',()) if r['digest']==freeze_digest]
        if not pending:raise ValueError('transfer was not frozen before observation')
        frozen=pending[0]
        truth=np.asarray(target_y,float)
        if truth.shape!=(len(frozen['predictions']),) or not np.isfinite(truth).all():
            raise ValueError('invalid revealed transfer observations')
        outcomes=self.state.setdefault('semantic_transfer_outcomes',[])
        y_digest=sha256(np.ascontiguousarray(truth,dtype='<f8').tobytes()).hexdigest()
        for old in outcomes:
            if old['freeze_digest']==freeze_digest:
                if old['target_sha256']!=y_digest:raise ValueError('conflicting target reveal')
                return old
        loss=float(np.mean((truth-np.asarray(frozen['predictions']))**2))
        base=float(np.mean((truth-np.asarray(frozen['affine_control_predictions']))**2))
        gain=float((base-loss)/max(base,1e-13))
        outcome={'schema':'atlas-genesis-semantic-transfer-observation/v1',
                 'freeze_digest':freeze_digest,'episode_id':frozen['episode_id'],
                 'source_digest':frozen['source_digest'],'source_operator_id':frozen['source_operator_id'],
                 'target_sha256':y_digest,'source_semantics_mse':loss,
                 'source_affine_ablation_mse':base,'relative_gain':gain,
                 'outcome':'POSITIVE' if gain>1e-10 else ('NEGATIVE' if gain < -1e-10 else 'TIED'),
                 'independent_WORLD_attestation':False,'scientific_law_promotion':False}
        outcome['digest']=fingerprint(outcome)
        outcomes.append(outcome);self.save()
        return outcome

    def semantic_knowledge_landscape(self) -> Mapping[str,Any]:
        """Read semantic memory as evidence, not as neuronal parameters."""
        rows=[]
        for source in self.state.get('semantic_operator_research_receipts',()):
            outcomes=[r for r in self.state.get('semantic_transfer_outcomes',())
                      if r.get('source_digest')==source['digest']]
            rows.append({'source_digest':source['digest'],
                         'operator_id':source.get('operator_id'),
                         'operator_arity':source.get('operator_arity'),
                         'axis_ids':source.get('axis_ids',[]),
                         'axis_arguments':source.get('axis_arguments',[]),
                         'source_status':source['status'],
                         'positive_transfers':sum(r['outcome']=='POSITIVE' for r in outcomes),
                         'negative_transfers':sum(r['outcome']=='NEGATIVE' for r in outcomes),
                         'tied_transfers':sum(r['outcome']=='TIED' for r in outcomes),
                         'independently_world_attested':False})
        return {'schema':'atlas-genesis-semantic-knowledge-landscape/v1',
                'operators':rows,'operator_count':len(rows),
                'signed_outcome_count':len(self.state.get('semantic_transfer_outcomes',())),
                'world_confirmation_count':0,'scientific_law_promotion':False}

    @staticmethod
    def contract() -> Mapping[str, Any]:
        return {'schema': GENESIS_SCHEMA, 'role': 'SUBORDINATE_BLANK_NEURAL_FIELD_OF_ATLAS',
                'no_loaded_scientific_knowledge': True, 'no_pretrained_weights': True,
                'scientific_claim_from_neural_activation': False,
                'finite_budget_not_permanent_ontology_ceiling': True,
                'expression_grammar': PRIMITIVES, 'memory_external_to_sealed_atlas': True,
                'mathematical_language_owner': 'FUNCTION-LANGUAGE-BIRTH',
                'born_expressions_licensed_by_crossfitted_residuals': True,
                'legacy_syntax_preserved': True,
                'permanent_expression_depth_ceiling': None,
                'evaluation_only_synthetic_worlds_are_not_WORLD_attestation': True,
                'contextual_applicability_from_observations': True,
                'negative_transfer_memory_is_append_only': True,
                'memory_never_claims_world_attestation': True,
                'unfamiliar_context_restores_open_search': True,
                'empirical_multiaxis_operator_birth':True,
                'operator_basis':'TRAIN_OBSERVATION_CONDITIONED_CHEBYSHEV_TENSOR',
                'new_operator_must_compete_with_legacy_candidates':True,
                'operator_semantics_are_known_mathematics_not_new_theorem':True,
                'operator_birth_can_claim_independent_WORLD':False,
                'operator_memory_is_research_local_append_only':True,
                'neural_structure_birth_dynamic_graph_drives_AST_expansion':True,
                'neural_structure_birth_no_pretrained_weights':True,
                'neural_structure_birth_requires_matched_cost_ablation':True,
                'neural_structure_birth_is_known_primitive_composition_not_new_math':True,
                'neural_semantic_birth_k_ary_axes_unbounded_by_grammar':True,
                'k_ary_semantics_executable_in_explicit_axis_space':True,
                'neural_activity_proposes_not_evaluates':True,
                'cross_world_transfer_freeze_before_reveal':True,
                'negative_semantic_transfer_persisted':True,
                'signed_transfer_prior_guides_neural_search_not_semantic_truth':True,
                'operator_is_empirical_known_math_not_global_novelty':True,
                'portable_semantic_knowledge_survives_blank_neural_state':True,
                'portable_semantic_snapshot_contains_no_neural_graph':True,
                'observed_conditional_program_birth':True,
                'observed_program_has_typed_conditional_and_affine_nodes':True,
                'observed_program_execution_without_neural_weights':True,
                'observed_program_portable_via_existing_F10_memory':True,
                'observed_program_global_new_primitive_proven':False,
                'observed_program_independently_WORLD_verified':False,
                'dynamic_state_transition_born_from_ordered_observations':True,
                'dynamic_state_executes_without_neural_weights':True,
                'dynamic_prequential_freeze_before_reveal':True,
                'dynamic_known_finite_delay_not_new_physics':True} 

    def knowledge_landscape(self) -> Mapping[str, Any]:
        """Evidence-sensitive classification without claiming finite universality.

        'Broad' means the same expression survived distinguishable measured
        contexts. It is NOT a theorem, universal law or independent WORLD
        attestation. Context and negative evidence remain append-only.
        """
        by_program={}
        for j in self.state.get('junctions',[]):
            p=j['program']
            by_program.setdefault(p,{'local_positive':0,'local_other':0,
                                      'prequential_positive':0,'prequential_negative':0,
                                      'prequential_tied':0,'positive_contexts':[]})
            obj=by_program[p]
            if float(j.get('measured_gain',0))>0:
                obj['local_positive']+=1
            else:obj['local_other']+=1
        for e in self.state.get('transfer_outcomes',[]):
            p=e['program']
            obj=by_program.setdefault(p,{'local_positive':0,'local_other':0,
                                         'prequential_positive':0,'prequential_negative':0,
                                         'prequential_tied':0,'positive_contexts':[]})
            g=float(e['relative_transfer_gain'])
            if g>1e-10:
                obj['prequential_positive']+=1
                obj['positive_contexts'].append(e['context_signature'])
            elif g < -1e-10:obj['prequential_negative']+=1
            else:obj['prequential_tied']+=1
        output={}
        for key,v in by_program.items():
            cs=v['positive_contexts']
            cross=any(self._context_similarity(a,b)<0.8 for i,a in enumerate(cs) for b in cs[i+1:])
            if v['prequential_negative'] and v['prequential_positive']:
                label='CONTEXT_DEPENDENT_POSITIVE_AND_NEGATIVE'
            elif v['prequential_negative']:
                label='OBSERVED_NEGATIVE_TRANSFER'
            elif cross and len(cs)>=2:
                label='BROAD_TRANSFER_CANDIDATE_UNVERIFIED'
            elif v['prequential_positive']:
                label='CONTEXT_SPECIFIC_TRANSFER_SUPPORT'
            else:
                label='UNRESOLVED_LOCAL_EXPERIENCE'
            output[key]={'class':label,
                         'local_positive':v['local_positive'],
                         'local_negative_or_inconclusive':v['local_other'],
                         'prequential_positive':v['prequential_positive'],
                         'prequential_negative':v['prequential_negative'],
                         'prequential_tied':v['prequential_tied']}
        counts={}
        for v in output.values():counts[v['class']]=counts.get(v['class'],0)+1
        return {'schema':'atlas-genesis-knowledge-landscape/v1',
                'universally_proven_laws':0,
                'empirical_classes':counts,
                'evidence_records':sum(len(self.state.get(key,[])) for key in ('junctions','transfer_outcomes')),
                'distinct_representations':len(by_program),
                'state_digest':self.state['digest'],
                'law_promotion':False,
                'independent_WORLD_attestation':False,
                'by_representation':output}

    def _neural_impulse(self, programs: list[tuple]) -> dict[str, float]:
        """Sparse recurrent root->learned junction->expression activation."""
        if not self.memory_enabled or not self.state['junctions']: return {}
        # Provisional/reusable experience is a graph topology, not a preset prior.
        selected = {token(p) for p in programs}
        junctions = [j for j in self.state['junctions'] if j['program'] in selected]
        keys = sorted({j['program'] for j in junctions})
        if not keys: return {}
        i_map = {k: i for i, k in enumerate(keys)}
        n = 1 + len(junctions) + len(keys)
        rr: list[int] = []
        cc: list[int] = []
        dd: list[float] = []
        for jdx, j in enumerate(junctions):
            pos = 1 + jdx; out = 1 + len(junctions) + i_map[j['program']]
            w = min(1.0, max(0.0, float(j['strength'])))
            if w <= 0: continue
            rr.extend((pos,0,out,pos)); cc.extend((0,pos,pos,out)); dd.extend((w,w,w,w))
        edges=sparse.coo_matrix((dd,(rr,cc)),shape=(n,n),dtype=float).tocsr()
        deg=np.asarray(edges.sum(axis=1)).ravel()
        iv=np.divide(1.,np.sqrt(deg),where=deg>0,out=np.zeros(n))
        edges=(sparse.diags(iv)@edges@sparse.diags(iv)).tocsr()
        u=np.zeros(n);u[0]=1.
        x=u.copy()
        for _ in range(3): x=np.tanh(.2*x+edges@x+.45*u)
        return {k: float(x[1+len(junctions)+i_map[k]]) for k in keys}


    @staticmethod
    def _observation_signature(X: np.ndarray, y: np.ndarray) -> list[float]:
        """Target-side observational shape, *never* a hidden held-out response.

        We project away affine trends and measure whether the remaining
        residual has repeatable morphology along generic primitive operators.
        The descriptor is not a preloaded domain tag or a fixed ontology; it
        merely routes provisional memories for the current finite tranche.
        """
        X=np.asarray(X,float);y=np.asarray(y,float)
        if X.ndim!=2 or y.ndim!=1 or len(X)!=len(y) or len(X)<4 or not np.isfinite(X).all() or not np.isfinite(y).all():
            raise ValueError('observational context requires finite X, y with >=4 rows')
        A=np.column_stack((np.ones(len(y)),X))
        # SVD least squares: avoids singular regression on repetitive actions.
        residual=y-A@np.linalg.lstsq(A,y,rcond=None)[0]
        norm=float(np.linalg.norm(residual))
        if norm<1e-12: return [0.]* (5*X.shape[1]+X.shape[1]*(X.shape[1]-1)//2)
        features=[]
        for j in range(X.shape[1]):
            v=X[:,j]
            features.extend((v*v,np.sin(v),np.cos(v),np.tanh(v),np.abs(v)))
        for j in range(X.shape[1]):
            for k in range(j+1,X.shape[1]):features.append(X[:,j]*X[:,k])
        fingerprint=[]
        for f in features:
            orth=f-A@np.linalg.lstsq(A,f,rcond=None)[0]
            denom=norm*float(np.linalg.norm(orth))
            fingerprint.append(float(abs(residual@orth)/denom) if denom>1e-12 else 0.)
        return fingerprint

    @staticmethod
    def _context_similarity(a: list[float], b: list[float]) -> float:
        if len(a)!=len(b) or not a:return 0.
        aa=np.asarray(a,float);bb=np.asarray(b,float)
        denom=float(np.linalg.norm(aa)*np.linalg.norm(bb))
        return float(aa@bb/denom) if denom>1e-12 else 0.

    def _contextual_knowledge(self, possible: list[tuple], X: np.ndarray, y: np.ndarray) -> dict[str, Any]:
        """Epistemic transfer status based only on previous observed outcomes.

        Predicted utility is a confidence-weighted proxy, NOT physical truth.
        No permanently fixed repertoire of formula nodes or axes is imposed.
        """
        sig=self._observation_signature(X,y)
        allowed={token(p) for p in possible}
        outcomes=self.state.get('transfer_outcomes',[])
        buckets={}
        for j in self.state['junctions']:
            k=j['program']
            if k not in allowed:continue
            prev=j.get('context_signature')
            if prev is None:continue
            sim=self._context_similarity(sig,prev)
            gain=float(j.get('measured_gain',0))
            buckets.setdefault(k,[]).append((sim,gain,'LOCAL_VALIDATION'))
        # Later-world prequential feedback may disagree with a within-world
        # observation. It is stronger evidence for transportability, but no
        # piece of the current world's hidden target is read here.
        for r in outcomes:
            k=r.get('program')
            if k not in allowed:continue
            sim=self._context_similarity(sig,r.get('context_signature',[]))
            buckets.setdefault(k,[]).append((sim,float(r['relative_transfer_gain']),'PREQUENTIAL_FEEDBACK'))
        info={}
        for k, observations in buckets.items():
            near=sorted(observations,key=lambda row:-row[0])[:8]
            # Empirical context gate: local evidence should not transfer
            # blindly to a different signal morphology. A near-neighbor
            # context also needs at least one positive experience.
            close=[(sim,g,src) for sim,g,src in near if sim>=0.8]
            if not close:
                info[k]={'class':'UNRESOLVED_OR_OUT_OF_CONTEXT','similarity':near[0][0],
                         'utility':0.,'evidence_count':0};continue
            weights=[sim**4 * (2. if src=='PREQUENTIAL_FEEDBACK' else 1.) for sim,g,src in close]
            avg=sum(w*g for w,(_,g,_) in zip(weights,close))/(sum(weights)+1e-12)
            # Explicit negative evidence dampens spurious learned memory.
            neg=sum(1 for _,g,_ in close if g<0)
            pos=sum(1 for _,g,_ in close if g>0)
            if avg<=0 or neg>pos:
                cls='MEASURED_NEGATIVE_OR_CONTEXTUAL'
            elif len(close)>=2 and pos>=2:
                cls='PROVISIONALLY_TRANSFERABLE'
            else:
                cls='CONTEXT_SPECIFIC_UNREPLICATED'
            info[k]={'class':cls,'similarity':near[0][0],
                     'utility':float(max(-1.,min(1.,avg))), 'evidence_count':len(close)}
        return {'signature':sig,'classification':info}

    def propose(self, arity: int, *, search_budget: int = 18, exploration_budget: int = 5,
                observed_X: np.ndarray | None = None, observed_y: np.ndarray | None = None,
                search_epoch: int = 0, operator_birth_budget: int | None = None) -> dict[str, Any]:
        """Recurrent thought + open-ended fair novelty stream (finite tranche)."""
        if arity < 1 or search_budget < 2 or exploration_budget < 1 or exploration_budget >= search_budget:
            raise ValueError('invalid world/finite budget')
        # Only generic known mathematical primitives; no known target world laws.
        base = []
        iterator = emit_programs(arity)
        for _ in range(search_budget + 55):
            base.append(next(iterator))
        # Bridge to the full Mathematical Invention function-language owner.
        # Diagnose ONLY the caller's observed learning partition. No hidden Y.
        operation_birth={'status':'NOT_REQUESTED','generated_languages':[]}
        if observed_X is not None and observed_y is not None:
            xx=np.asarray(observed_X,float); yy=np.asarray(observed_y,float)
            if xx.ndim!=2 or xx.shape[1]!=arity or yy.shape!=(len(xx),) or not np.isfinite(xx).all() or not np.isfinite(yy).all():
                raise ValueError('invalid observations for operator birth')
            operation_birth=diagnose_genesis_operation_gap(xx, yy)
            # The shared owner supplies the operation universe; structural
            # evaluators are generic, never target-law formula templates.
            from source.organs.mathematics.mathematical_invention import FunctionLanguageBirthEngine
            contract=FunctionLanguageBirthEngine().contract()
            available={str(op) for ops in contract['candidate_operations'].values() for op in ops}
            operation_birth['open_mathematical_operations']=sorted(available)
        memory_expr = [to_tuple(json.loads(k)) for k in self.state['nodes']]
        valid_m = [p for p in memory_expr if max_axis(p) < arity]
        full = {token(p): p for p in [*base, *valid_m]}
        possible = list(full.values())
        pulse = self._neural_impulse(possible)
        context={'signature':None,'classification':{}}
        if (observed_X is None) != (observed_y is None):
            raise ValueError('X and y must both be present for contextual transfer')
        if observed_X is not None:
            context=self._contextual_knowledge(possible,np.asarray(observed_X),np.asarray(observed_y))
        classifications=context['classification']
        # No blind global synapse priority. Contextual positive evidence
        # may compete for finite slots, but never blocks global dovetail.
        trusted=[p for p in valid_m if classifications.get(token(p),{}).get('class') in
                 {'PROVISIONALLY_TRANSFERABLE','CONTEXT_SPECIFIC_UNREPLICATED'}
                 and classifications[token(p)]['utility']>0]
        ranked=sorted(trusted,key=lambda p:(-classifications[token(p)]['utility']*classifications[token(p)]['similarity']
                                            -0.03*pulse.get(token(p),0),token(p)))
        if search_epoch<0:raise ValueError('negative search epoch')
        picks: list[tuple] = []
        seen_pick: set[str] = set()
        def nominate(p: tuple) -> None:
            k=token(p)
            if k not in seen_pick and len(picks)<search_budget:
                seen_pick.add(k);picks.append(p)
        # One deterministic fair open-frontier scheduler for BOTH agents:
        # it depends on epoch rather than past experience. The same five
        # anchored primitives survive context changes. Only a finite
        # fraction of remaining slots can be occupied by prior proposals.
        protected=max(1,search_budget//3)
        gen=emit_programs(arity)
        for _ in range(protected):nominate(next(gen))
        # Advancing by at most the finite per-epoch exploration tranche
        # ensures every finite expression is eventually considered.
        offset=protected+search_epoch*max(1,exploration_budget)
        for _ in range(max(0,offset-protected)):next(gen)
        for _ in range(exploration_budget):nominate(next(gen))
        # Memory can occupy a small, nonmandatory proposal tranche. When
        # context does not support transfer, these slots go to open search.
        memory_slots=max(0,search_budget-protected-exploration_budget)
        # Preserve the COMPLETE legacy Genesis proposal tranche. New mathematical
        # language does not steal slots from earlier mathematical capabilities.
        for p in ranked[:memory_slots]:nominate(p)
        while len(picks)<search_budget:nominate(next(gen))
        legacy_count=len(picks)
        if operator_birth_budget is None:
            operator_birth_budget=max(1,search_budget//2)
        if operator_birth_budget<0:raise ValueError('negative operator birth budget')
        born_added=0
        if operator_birth_budget and (operation_birth.get('generated_languages') or operation_birth.get('open_mathematical_operations')):
            for p in born_mathematical_expressions(arity, operation_birth,
                                                   search_epoch=search_epoch,
                                                   budget=operator_birth_budget*2):
                k=token(p)
                if k not in seen_pick and born_added<operator_birth_budget:
                    picks.append(p);seen_pick.add(k);born_added+=1
        self._pending_cursor=offset+exploration_budget
        return {'programs':picks,'pulse':pulse,'state_digest':self.state['digest'],
                'context_signature':context['signature'],'transfer_classification':classifications,
                'memory_nodes':len(self.state['nodes']),'experience_junctions':len(self.state['junctions']),
                'search_epoch':search_epoch,'protected_open_slots':protected+exploration_budget,
                'legacy_search_candidates_preserved':legacy_count,
                'additional_operator_birth_candidates':born_added,
                'total_expression_budget':len(picks),
                'mathematical_invention_language_birth_status':operation_birth.get('status'),
                'mathematical_invention_language_birth_digest':operation_birth.get('digest'),
                'born_language_programs_proposed':born_added,
                'mathematical_invention_grammar_not_a_genesis_only_catalog':True,
                'unexecutable_signatures_deferred_not_discarded':True}

    def fit_and_freeze(self, X: np.ndarray, y: np.ndarray, proposed: Mapping[str, Any], *,
                       validation_indices: np.ndarray, complexity_penalty: float = 0.002) -> dict[str, Any]:
        if X.ndim != 2 or len(X) != len(y): raise ValueError('invalid observations')
        v = np.asarray(validation_indices, dtype=int)
        if len(v)<2 or len(X)-len(v)<3 or len(np.unique(v))!=len(v): raise ValueError('invalid validation partition')
        t = np.array([i for i in range(len(X)) if i not in set(v)], dtype=int)
        scored = []
        for p in proposed['programs']:
            with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
                z = calc(p, X)
            if not np.all(np.isfinite(z)) or np.max(np.abs(z))>1e12: continue
            try:
                w = model_fit(X[t], y[t], z[t]); yh=model_predict(X[v], z[v], w)
            except np.linalg.LinAlgError:
                continue
            if not np.all(np.isfinite(yh)): continue
            loss=float(np.mean(np.square(yh-y[v])))
            score=loss+complexity_penalty*depth(p)
            # Neural memory affects the *proposal list*. Never change scientific
            # validation criterion using untrusted prior/excitation.
            scored.append({'program': p, 'loss': loss, 'score': score})
        # Independent no-new-representation baseline from identical measured
        # partition. It cannot access held-out answers.
        Zt=np.column_stack((np.ones(len(t)), X[t]))
        Zv=np.column_stack((np.ones(len(v)), X[v]))
        A=Zt.T@Zt + .001*np.eye(Zt.shape[1]); A[0,0] -= .001
        w0=np.linalg.solve(A,Zt.T@y[t]); baseline_mse=float(np.mean((Zv@w0-y[v])**2))
        scored.sort(key=lambda r: (r['score'], token(r['program'])))
        if not scored: raise ValueError('no evaluable hypotheses')
        winner=scored[0]['program']; phi=calc(winner,X); coef=model_fit(X,y,phi)
        frozen={'schema':'atlas-neural-genesis-freeze/v1','program':token(winner),'coefficients':list(map(float,coef)),
                'num_observations':len(y),'axis_count':X.shape[1],
                'evaluated_programs':len(scored),'state_prior_digest':proposed['state_digest'],
                'validation_score':scored[0]['score'],
                'target_access_before_freeze':False,'world_attestation':False,
                'mathematical_invention_language_birth_digest':proposed.get('mathematical_invention_language_birth_digest'),
                'mathematical_invention_language_birth_status':proposed.get('mathematical_invention_language_birth_status'),
                'legacy_candidates_preserved':proposed.get('legacy_search_candidates_preserved'),
                'born_language_candidates_evaluated':proposed.get('additional_operator_birth_candidates'),
                'numeric_proposal_is_not_scientific_law':True}
        frozen['digest']=fingerprint(frozen)
        return {'frozen':frozen,'scored':scored,'winner':winner,'linear_baseline_validation_mse':baseline_mse}

    @staticmethod
    def predict_frozen(frozen: Mapping[str, Any], X: np.ndarray) -> np.ndarray:
        if frozen['digest'] != fingerprint({k:v for k,v in frozen.items() if k!='digest'}):
            raise ValueError('frozen prediction was modified')
        if X.shape[1] != frozen['axis_count']: raise ValueError('axis mismatch')
        p=to_tuple(json.loads(frozen['program']))
        with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
            z=calc(p,X)
            if not np.all(np.isfinite(z)):
                raise ValueError('frozen expression outside its numerical domain')
            output=model_predict(X,z,np.asarray(frozen['coefficients']))
        if not np.all(np.isfinite(output)):
            raise ValueError('frozen prediction is nonfinite in this domain')
        return output

    def learn(self, proposed: Mapping[str, Any], fitted: Mapping[str, Any],
              *, episode_id: str, observation_count: int) -> dict[str, Any]:
        """Experience-based synapse birth, never reads evaluation targets."""
        if not self.memory_enabled: return {'status':'MEMORY_RESET_CONTROL','new_junctions':0}
        if any(x['episode_id'] == episode_id for x in self.state['junctions']):
            return {'status':'EXPERIENCE_ALREADY_RECORDED','new_junctions':0,
                    'state_digest':self.state['digest'],'worlds_seen':self.state['worlds_seen']}
        # Experience attribution uses only previously observed within-world
        # validation data; the final hidden test is NEVER observed here.
        scored=fitted['scored']; best=scored[0]
        old_n=len(self.state['junctions'])
        loss_scale=max(x['loss'] for x in scored) + 1.e-10
        # Positive and negative records coexist: attention is excitatory only
        # for a hypothesis that beats the generic linear comparison.
        # The baseline's actual frozen measured score is supplied by the
        # experiment; never infer success from relative rank alone.
        baseline_loss=float(fitted.get('linear_baseline_validation_mse', float('inf')))
        for rank,row in enumerate(scored[:5]):
            pstr=token(row['program'])
            self.state['nodes'].setdefault(pstr, {'first_episode':episode_id,'uses':0})
            self.state['nodes'][pstr]['uses'] += 1
            gain = 0.0 if not math.isfinite(baseline_loss) else (baseline_loss-row['loss'])/(baseline_loss+1.e-10)
            gain=max(-1., min(1., gain))
            status='MEASURED_POSITIVE_EXPERIENCE' if gain>0.025 else 'MEASURED_NEGATIVE_OR_INCONCLUSIVE_EXPERIENCE'
            self.state['junctions'].append({'episode_id':episode_id,'program':pstr,
                                  'strength':float(max(0., gain)),'measured_gain':float(gain),
                                  'context_signature':proposed.get('context_signature'),
                                  'status':status,
                                  'evidence_tier':'MEASURED_WITHIN_WORLD_VALIDATION_NOT_WORLD_ATTESTATION'})
        self.state['worlds_seen']+=1
        self.state['observations_seen']+=observation_count
        self.state['cumulative_reward']+=float(max(0, (baseline_loss-best['loss'])/(baseline_loss+1.e-10))) if math.isfinite(baseline_loss) else 0.
        self.state['novelty_cursor'] = int(getattr(self, '_pending_cursor',0))
        self.save()
        return {'status':'RESEARCH_MEMORY_UPDATED','new_junctions':len(self.state['junctions'])-old_n,
                'nodes':len(self.state['nodes']),'worlds_seen':self.state['worlds_seen'],
                'state_digest':self.state['digest']}




    def remember_frozen_trial(self, *, episode_id: str, treated_frozen: Mapping[str, Any],
                              control_frozen: Mapping[str, Any],
                              treated_predictions: np.ndarray, control_predictions: np.ndarray,
                              context_signature: list[float]) -> Mapping[str, Any]:
        """Bind target-free future predictions BEFORE results are revealed.

        This record remains external to the canonical scientific Atlas state.
        The two frozen vectors can only be evaluated against the same later
        target vector. A proposed or fabricated feedback is NOT WORLD trust.
        """
        if not self.memory_enabled:return {'status':'MEMORY_RESET_CONTROL'}
        if not any(j.get('episode_id')==episode_id for j in self.state['junctions']):
            raise ValueError('cannot freeze unobserved Genesis episode')
        for f in (treated_frozen,control_frozen):
            if f['digest']!=fingerprint({k:v for k,v in f.items() if k!='digest'}):
                raise ValueError('invalid frozen model digest')
        a=np.asarray(treated_predictions,float);b=np.asarray(control_predictions,float)
        if a.ndim!=1 or b.shape!=a.shape or not len(a) or not np.isfinite(a).all() or not np.isfinite(b).all():
            raise ValueError('invalid target-free frozen vectors')
        trial={'episode_id':episode_id,'program':treated_frozen['program'],
               'treated_freeze_digest':treated_frozen['digest'],
               'control_freeze_digest':control_frozen['digest'],
               'treated_predictions':a.tolist(),'control_predictions':b.tolist(),
               'context_signature':list(map(float,context_signature)),
               'status':'FROZEN_PENDING_EXTERNAL_TARGET',
               'evidence_tier':'RESEARCH_LOCAL_NOT_ATTESTED'}
        trial['digest']=fingerprint(trial)
        pending=self.state.setdefault('pending_prediction_trials',{})
        old=pending.get(episode_id)
        if old is not None:
            if old['digest']!=trial['digest']:
                raise ValueError('conflicting frozen trial for episode')
            return {'status':'FROZEN_TRIAL_ALREADY_RECORDED','trial_digest':old['digest']}
        pending[episode_id]=trial
        self.save()
        return {'status':'FROZEN_TRIAL_RECORDED','trial_digest':trial['digest']}

    def receive_frozen_trial_targets(self, *, episode_id: str, target_y: np.ndarray,
                                     freeze_digest: str) -> Mapping[str, Any]:
        """Prequential scoring; changes only *future* proposal memory.

        The caller supplies a measurement but not the loss or the winning
        verdict, preventing direct manipulation of synaptic confidence.
        Without external attestation it remains an observational receipt.
        """
        trial=self.state.get('pending_prediction_trials',{}).get(episode_id)
        if not trial or trial['digest']!=fingerprint({k:v for k,v in trial.items() if k!='digest'}):
            raise ValueError('unknown or tampered frozen prediction trial')
        if trial['treated_freeze_digest']!=freeze_digest:
            raise ValueError('feedback does not bind to frozen model')
        y=np.asarray(target_y,float)
        if y.ndim!=1 or len(y)!=len(trial['treated_predictions']) or not np.isfinite(y).all():
            raise ValueError('future observation vector invalid')
        target_digest=sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest()
        previous=[x for x in self.state.get('transfer_outcomes',[]) if x['episode_id']==episode_id]
        if previous:
            if previous[0].get('target_digest')!=target_digest:
                raise ValueError('conflicting observations for evaluated freeze')
            return {'status':'FEEDBACK_ALREADY_RECORDED','state_digest':self.state['digest']}
        a=np.asarray(trial['treated_predictions'],float)
        b=np.asarray(trial['control_predictions'],float)
        receipt=self.observe_transfer_outcome(
            episode_id=episode_id,prior_context=trial['context_signature'],
            program=trial['program'],treated_mse=float(np.mean((a-y)**2)),
            control_mse=float(np.mean((b-y)**2)),freeze_digest=freeze_digest,
            target_digest=target_digest)
        return {**receipt,'target_digest':target_digest,'evidence_tier':'PREQUENTIAL_UNATTESTED'}

    def observe_transfer_outcome(self, *, episode_id: str, prior_context: list[float] | None,
                                 program: str, treated_mse: float, control_mse: float,
                                 freeze_digest: str, target_digest: str | None = None) -> dict[str, Any]:
        """Append-only feedback only AFTER immutable predictions were scored.

        A held-out world may train *future* worlds in an online protocol;
        this never revises its own frozen output or grants WORLD attestation.
        """
        if not self.memory_enabled:return {'status':'MEMORY_RESET_CONTROL'}
        if not freeze_digest or not program or not episode_id or prior_context is None:
            raise ValueError('outcome must bind episode, context, formula and freeze')
        if not all(math.isfinite(z) and z>=0 for z in (treated_mse,control_mse)):
            raise ValueError('invalid observed losses')
        if not any(j.get('episode_id')==episode_id for j in self.state['junctions']):
            raise ValueError('transfer feedback without preceding measured episode')
        events=self.state.setdefault('transfer_outcomes',[])
        for e in events:
            if e['episode_id']==episode_id:
                if e['freeze_digest']!=freeze_digest or (target_digest is not None and e.get('target_digest')!=target_digest):raise ValueError('conflicting feedback for same episode')
                return {'status':'FEEDBACK_ALREADY_RECORDED','state_digest':self.state['digest']}
        gain=(control_mse-treated_mse)/(max(control_mse,1e-12))
        event={'episode_id':episode_id,'program':program,'context_signature':prior_context,
               'relative_transfer_gain':float(max(-2.,min(2.,gain))),
               'treated_mse':float(treated_mse),'control_mse':float(control_mse),
               'freeze_digest':freeze_digest,'target_digest':target_digest,
               'epistemic_status':'PREQUENTIAL_PERFORMANCE_ONLY_NOT_SCIENTIFIC_LAW'}
        event['digest']=fingerprint(event)
        events.append(event)
        self.save()
        return {'status':'PREQUENTIAL_TRANSFER_EVIDENCE_RECORDED','outcome_digest':event['digest'],
                'state_digest':self.state['digest']}

def max_axis(expr: tuple) -> int:
    return int(expr[1]) if _is_leaf(expr) else max(max_axis(c) for c in expr[1:] if isinstance(c, tuple))


# Causal coordinates depend only on interventions strictly preceding each observation.
def causal_intervention_history_coordinates(u):
    """Generic state candidates computed solely from interventions up to t.

    No measured current, future response, or model-fitted coefficient appears
    in the coordinate construction.  Every axis has an executable definition.
    """
    v=np.asarray(u,dtype=float)
    if v.ndim!=1 or not np.isfinite(v).all():
        raise ValueError('invalid causal intervention sequence')
    result={}
    for alpha in (0.2,0.5,0.8):
        # normalized geometrically decaying exposure history, *excluding* u[t]
        r=np.zeros(len(v))
        state=0.
        for k in range(len(v)):
            r[k]=state
            state=alpha*state+(1-alpha)*float(v[k])
        result[f'exposure_history_alpha_{alpha:.1f}']=r
    result['preceding_exposure_difference']=np.r_[0.,np.diff(v)]
    return result

