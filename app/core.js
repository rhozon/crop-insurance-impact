/* Arithmetic of the page, ported from the Python package (cix.power). tests/test_js_port.py runs it under
   Node and compares with Python. */
(function (root) {
  'use strict';

  // erfc(x) for x >= 0: Maclaurin series of erf below 2, continued fraction (evaluated backwards) above,
  // so that the lower tail of the normal keeps its relative precision
  function erfc(x) {
    if (x < 2) {
      var sum = x, term = x, n = 0;
      while (Math.abs(term) > 1e-17 * Math.abs(sum) && n < 200) { n++; term *= -x * x / n; sum += term / (2 * n + 1); }
      return 1 - 2 / Math.sqrt(Math.PI) * sum;
    }
    var t = 0, k;
    for (k = 120; k >= 1; k--) t = (k / 2) / (x + t);
    return Math.exp(-x * x) / Math.sqrt(Math.PI) / (x + t);
  }
  function pnorm(z) { var x = Math.abs(z) / Math.SQRT2, c = 0.5 * erfc(x); return z < 0 ? c : 1 - c; }

  // inverse normal (Acklam), refined by two Newton steps
  function qnorm(p) {
    var a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
    var b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01];
    var c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
    var d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00];
    var q, r, x, pl = 0.02425;
    if (p < pl) { q = Math.sqrt(-2 * Math.log(p)); x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    else if (p <= 1 - pl) { q = p - 0.5; r = q * q; x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1); }
    else { q = Math.sqrt(-2 * Math.log(1 - p)); x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    for (var i = 0; i < 2; i++) { var e = pnorm(x) - p, u = e * Math.sqrt(2 * Math.PI) * Math.exp(x * x / 2); x = x - u / (1 + x * u / 2); }
    return x;
  }

  function se(n, p, m, r, rho, sigma) {
    var k = (1 + (m - 1) * rho) / m + (1 + (r - 1) * rho) / r - 2 * rho;
    return Math.sqrt(sigma * sigma / (n * p * (1 - p)) * Math.max(k, 0));
  }
  function mde(n, p, m, r, rho, sigma, alpha, power) {
    alpha = alpha == null ? 0.05 : alpha; power = power == null ? 0.8 : power;
    return (qnorm(1 - alpha / 2) + qnorm(power)) * se(n, p, m, r, rho, sigma);
  }
  function power(effect, n, p, m, r, rho, sigma, alpha) {
    alpha = alpha == null ? 0.05 : alpha;
    var s = se(n, p, m, r, rho, sigma), z = qnorm(1 - alpha / 2);
    return pnorm(Math.abs(effect) / s - z) + pnorm(-Math.abs(effect) / s - z);
  }

  var C = {pnorm: pnorm, qnorm: qnorm, se: se, mde: mde, power: power};
  if (typeof module !== 'undefined' && module.exports) module.exports = C;
  else root.CIX = C;
})(this);
