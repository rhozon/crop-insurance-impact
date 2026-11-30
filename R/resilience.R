# Drought and insurance coverage: does a municipality with more subsidised insurance cut its grain area less
# after a drought, and how much of the loss do indemnities replace? Fixed effects for municipality and for
# state x year (fixest), standard errors clustered by municipality.
# Usage: Rscript R/resilience.R <work dir> <results dir>

suppressPackageStartupMessages({ library(data.table); library(fixest) })

tidy <- function(m) {
  ct <- as.data.table(coeftable(m), keep.rownames = "term")
  ct[, .(term, est = Estimate, se = `Std. Error`, p = `Pr(>|t|)`)]
}

run <- function(work, results) {
  d <- as.data.table(arrow::read_parquet(file.path(work, "analysis.parquet")))
  setorder(d, ibge, year)
  d[, `:=`(cov_lag = shift(coverage), next_dlog_area = shift(log_planted, -1) - log_planted,
           dlog_value = log_value - shift(log_value), dlog_area = log_planted - shift(log_planted)), by = ibge]
  d[, drought := as.integer(spi6_feb <= -1)]
  d[, uf_year := paste(uf_code, year)]
  # South, Southeast and Centre-West: the February SPI-6 (September to February) is the summer crop season there;
  # in the North and Northeast the main season starts later and the index would measure the dry season
  s <- d[year >= 2007 & year <= 2023 & !is.na(cov_lag) & !is.na(spi6_feb) & (uf_code %/% 10) %in% c(3, 4, 5)]
  s[, cov_bin := cut(cov_lag, c(-Inf, 0.05, 0.2, 0.4, Inf), labels = c("under 5%", "5-20%", "20-40%", "40% or more"))]
  m_next <- feols(next_dlog_area ~ drought * cov_lag | ibge + uf_year, data = s, cluster = ~ibge)
  m_val <- feols(dlog_value ~ drought * cov_lag | ibge + uf_year, data = s, cluster = ~ibge)
  m_bins <- feols(next_dlog_area ~ i(cov_bin, drought, ref = "under 5%") + drought | ibge + uf_year, data = s, cluster = ~ibge)
  # indemnity per hectare planted in drought years against other years, by coverage bin
  ind <- s[, .(indemnity_per_ha = sum(indemnity_drought) / sum(planted_ha), n = .N), by = .(drought, cov_bin)][order(drought, cov_bin)]
  freq <- d[year >= 2000, .(share_drought = mean(spi6_feb <= -1, na.rm = TRUE)), by = year][order(year)]
  out <- list(n_obs = nrow(s), n_units = uniqueN(s$ibge), next_area = tidy(m_next), value = tidy(m_val),
              bins = tidy(m_bins), indemnity = ind, drought_share_by_year = freq)
  jsonlite::write_json(out, file.path(results, "resilience.json"), auto_unbox = TRUE, digits = 8, pretty = TRUE,
                       na = "null")
}

if (sys.nframe() == 0) {
  args <- commandArgs(trailingOnly = TRUE)
  run(args[1], args[2])
}
