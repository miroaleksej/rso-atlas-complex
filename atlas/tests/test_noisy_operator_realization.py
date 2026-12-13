import numpy as np
from source.lawspace.theory_compiler import PrimitiveFieldOperatorCoordinateBirthOwner as Owner


def test_robust_local_polynomial_derivative_beats_pointwise_fd_on_noisy_sine():
    x=np.linspace(0.0,2*np.pi,101); clean=np.sin(x)
    rng=np.random.default_rng(12345); noisy=clean+rng.normal(0.0,0.01,size=clean.shape)
    truth=np.cos(x)
    raw=Owner._differentiate(noisy,x,0,1)
    robust=Owner._differentiate_local_polynomial(noisy,x,0,1,max_window=13,polyorder=3)
    mask=np.isfinite(raw)&np.isfinite(robust)
    raw_rmse=float(np.sqrt(np.mean((raw[mask]-truth[mask])**2)))
    robust_rmse=float(np.sqrt(np.mean((robust[mask]-truth[mask])**2)))
    assert robust_rmse < raw_rmse


def test_default_estimator_remains_legacy_and_robust_is_explicit():
    assert Owner._normalize_operator_estimation(None)["mode"] == "FINITE_DIFFERENCE_7PT"
    cfg=Owner._normalize_operator_estimation({"mode":"LOCAL_POLYNOMIAL_ROBUST","max_window":13,"polyorder":3})
    assert cfg["mode"] == "LOCAL_POLYNOMIAL_ROBUST"
    assert cfg["max_window"] == 13
