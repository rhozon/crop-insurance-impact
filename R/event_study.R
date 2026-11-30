# Staggered adoption of the subsidised crop insurance (PSR), municipality x year 2000-2024.
# Naive two-way fixed effects and its Goodman-Bacon decomposition; Callaway and Sant'Anna (doubly robust,
# pre-programme covariates; never-treated and not-yet-treated controls); Sun and Abraham (fixest::sunab);
# Rambachan and Roth sensitivity bounds (HonestDiD) on the Sun-Abraham event study.
# Usage: Rscript R/event_study.R <work dir> <results dir>

suppressPackageStartupMessages({
  library(data.table); library(fixest)
})

outcomes <- c(log_planted = "Grain area planted (log)", log_value = "Value of grain output (log)",
              soy_yield = "Soybean yield (kg/ha)",
              log_planted_dt = "Grain area planted (log), net of each municipality's 2000-2005 trend",
              log_value_dt = "Value of grain output (log), net of each municipality's 2000-2005 trend",
              soy_yield_dt = "Soybean yield (kg/ha), net of each municipality's 2000-2005 trend")

es_cs <- function(d, y, control, xf = ~ log_pre_area + soy_share_pre) {
  att <- did::att_gt(yname = y, tname = "year", idname = "ibge", gname = "g", data = as.data.frame(d),
                     xformla = xf, control_group = control, est_method = "dr", base_period = "varying",
                     allow_unbalanced_panel = FALSE, bstrap = TRUE, biters = 499, clustervars = "ibge")
  dyn <- did::aggte(att, type = "dynamic", min_e = -6, max_e = 12, na.rm = TRUE)
  simple <- did::aggte(att, type = "simple", na.rm = TRUE)
  list(es = data.table(e = dyn$egt, att = dyn$att.egt, se = dyn$se.egt,
                       lo = dyn$att.egt - dyn$crit.val.egt * dyn$se.egt, hi = dyn$att.egt + dyn$crit.val.egt * dyn$se.egt),
       overall = list(att = simple$overall.att, se = simple$overall.se),
       pretest_p = if (!is.null(att$Wpval)) att$Wpval else NA_real_)
}

es_sa <- function(d, y) {
  d <- copy(d); d[, g_sa := fifelse(g == 0, 10000L, g)]
  m <- feols(as.formula(paste(y, "~ sunab(g_sa, year, ref.p = -1) | ibge + year")), data = d, cluster = ~ibge)
  ct <- as.data.table(coeftable(m), keep.rownames = "term")
  ct <- ct[grepl("^year::", term)]
  ct[, e := as.integer(sub("year::", "", term))]
  list(model = m, es = ct[e >= -6 & e <= 12, .(e, att = Estimate, se = `Std. Error`,
                                               lo = Estimate - 1.96 * `Std. Error`, hi = Estimate + 1.96 * `Std. Error`)],
       overall = { a <- summary(m, agg = "ATT")$coeftable; list(att = a["ATT", 1], se = a["ATT", 2]) })
}

honest <- function(m) {
  # relative-magnitude bounds for the average of the first three post periods
  b <- coef(m); V <- vcov(m)
  keep <- grep("^year::", names(b))
  ev <- as.integer(sub("year::", "", names(b)[keep]))
  o <- order(ev); keep <- keep[o]; ev <- ev[o]
  sel <- ev >= -6 & ev <= 3
  keep <- keep[sel]; ev <- ev[sel]
  pre <- sum(ev < 0); post <- sum(ev >= 0)
  lvec <- c(rep(1 / 3, 3), rep(0, post - 3))
  res <- HonestDiD::createSensitivityResults_relativeMagnitudes(
    betahat = b[keep], sigma = V[keep, keep], numPrePeriods = pre, numPostPeriods = post,
    l_vec = lvec, Mbarvec = c(0, 0.5, 1, 1.5, 2))
  orig <- HonestDiD::constructOriginalCS(betahat = b[keep], sigma = V[keep, keep], numPrePeriods = pre,
                                         numPostPeriods = post, l_vec = lvec)
  # smoothness bounds: M = 0 lets the pre-adoption trend continue linearly; M > 0 lets its slope change
  sd <- HonestDiD::createSensitivityResults(betahat = b[keep], sigma = V[keep, keep], numPrePeriods = pre,
                                            numPostPeriods = post, l_vec = lvec, Mvec = c(0, 0.01, 0.02, 0.05))
  list(bounds = as.data.table(res)[, .(Mbar, lb, ub)], smooth = as.data.table(sd)[, .(M, lb, ub)],
       original = list(lb = orig$lb, ub = orig$ub))
}

bacon_dec <- function(d, y) {
  d <- copy(d); d[, D := as.integer(g > 0 & year >= g)]
  b <- bacondecomp::bacon(as.formula(paste(y, "~ D")), data = as.data.frame(d), id_var = "ibge", time_var = "year",
                          quietly = TRUE)
  as.data.table(b)[, .(weight = sum(weight), estimate = weighted.mean(estimate, weight)), by = type]
}

run <- function(work, results) {
  d <- as.data.table(arrow::read_parquet(file.path(work, "analysis.parquet")))
  out <- list(outcomes = as.list(outcomes), n_units = uniqueN(d$ibge),
              cohorts = d[, .(units = uniqueN(ibge)), by = g][order(g)])
  for (y in names(outcomes)) {
    dy <- d[!is.na(get(y))]
    dy <- dy[, if (.N == uniqueN(d$year)) .SD, by = ibge]  # balanced for Bacon and did
    tw <- feols(as.formula(paste(y, "~ D | ibge + year")), data = dy[, D := as.integer(g > 0 & year >= g)], cluster = ~ibge)
    sa <- es_sa(dy, y)
    res <- list(n = uniqueN(dy$ibge),
                twfe = list(att = unname(coef(tw)["D"]), se = unname(se(tw)["D"])),
                bacon = bacon_dec(dy, y),
                cs_never = es_cs(dy, y, "nevertreated"),
                cs_notyet = es_cs(dy, y, "notyettreated"),
                sa = sa[c("es", "overall")],
                honest = tryCatch(honest(sa$model), error = function(e) list(error = conditionMessage(e))))
    out[[y]] <- res
    message("done ", y)
  }
  jsonlite::write_json(out, file.path(results, "event_study.json"), auto_unbox = TRUE, digits = 8, pretty = TRUE,
                       na = "null")
}

if (sys.nframe() == 0) {
  args <- commandArgs(trailingOnly = TRUE)
  run(args[1], args[2])
}
