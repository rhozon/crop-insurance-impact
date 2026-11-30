# Sensitivity to the adoption threshold: the main estimator (Callaway and Sant'Anna, doubly robust,
# not-yet-treated controls) and naive TWFE with adoption defined at 1% and 10% of grain area insured
# (the main results use 5%). Reuses the functions of R/event_study.R.
# Usage: Rscript R/sensitivity.R <work dir> <results dir>

args0 <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("^--file=", "", args0[grep("^--file=", args0)])))
source(file.path(here, "event_study.R"))

run_sens <- function(work, results) {
  d0 <- as.data.table(arrow::read_parquet(file.path(work, "analysis.parquet")))
  out <- list()
  for (th in c("g1", "g10")) {
    d <- copy(d0)[, g := get(th)]
    res <- list(cohorts = d[, .(units = uniqueN(ibge)), by = g][order(g)])
    for (y in names(outcomes)) {
      dy <- d[!is.na(get(y))]
      dy <- dy[, if (.N == uniqueN(d$year)) .SD, by = ibge]
      tw <- feols(as.formula(paste(y, "~ D | ibge + year")), data = dy[, D := as.integer(g > 0 & year >= g)], cluster = ~ibge)
      res[[y]] <- list(n = uniqueN(dy$ibge), twfe = list(att = unname(coef(tw)["D"]), se = unname(se(tw)["D"])),
                       cs_notyet = es_cs(dy, y, "notyettreated"))
      message("done ", th, " ", y)
    }
    out[[th]] <- res
  }
  jsonlite::write_json(out, file.path(results, "sensitivity.json"), auto_unbox = TRUE, digits = 8, pretty = TRUE,
                       na = "null")
}

args <- commandArgs(trailingOnly = TRUE)
run_sens(args[1], args[2])
