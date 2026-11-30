library(testthat)

d <- read.csv(normalizePath("../../tests/fixtures/did_panel.csv"))

check <- function(control, file) {
  ref <- read.csv(normalizePath(file.path("../../tests/fixtures", file)))
  a <- did::att_gt(yname = "y", tname = "t", idname = "id", gname = "g", data = d, control_group = control,
                   base_period = "varying", bstrap = FALSE, est_method = "reg")
  r <- data.frame(g = a$group, t = a$t, att = a$att)
  m <- merge(ref, r, by = c("g", "t"), suffixes = c("_py", "_r"))
  expect_equal(nrow(m), nrow(ref))
  expect_equal(m$att_r, m$att_py, tolerance = 1e-8)
}

test_that("group-time ATT in R (did) equals the Python estimator, never-treated controls", {
  check("nevertreated", "did_att_never.csv")
})

test_that("group-time ATT in R (did) equals the Python estimator, not-yet-treated controls", {
  check("notyettreated", "did_att_notyet.csv")
})
