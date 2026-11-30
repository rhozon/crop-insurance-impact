# Crop insurance subsidies in Brazil: farms, drought and what the estimators say

An impact evaluation of Brazil's crop insurance premium subsidy (Programa de Subvenção ao Prêmio do Seguro
Rural, PSR) on 2,754 grain-producing municipalities, 2000-2024, on public data and with no personal data:

1. **The insurance, without the people.** 1,710,869 subsidised policies (2006-2025) are added up by
   municipality, year and crop while they stream in; names, documents and coordinates never reach disk.
2. **A municipal panel in DuckDB SQL** joining the policies, IBGE's municipal crop statistics and a
   six-month Standardised Precipitation Index computed from CRU TS 4.09 rainfall at each municipality.
3. **Staggered difference in differences.** Naive two-way fixed effects and its Goodman-Bacon decomposition;
   Callaway and Sant'Anna (doubly robust, never- and not-yet-treated controls) and Sun and Abraham in R; the
   group-time estimator also in Python, tested for parity with the R `did` package.
4. **Parallel trends, tested and stressed.** Pre-adoption coefficients and joint test, Rambachan-Roth
   relative-magnitude and smoothness bounds (HonestDiD), and every outcome again net of each municipality's
   own 2000-2005 trend.
5. **Drought and resilience.** Next-season grain area after a drought by insurance coverage, with
   municipality and state-by-year fixed effects, and indemnities per hectare.
6. **A power calculator** for difference-in-differences designs (McKenzie, 2012), in Python and in the
   page's JavaScript, tested against simulation and for parity.

The page with the results and an app that runs in the browser:
[rhozon.github.io/portfolio/crop-insurance-impact.html](https://rhozon.github.io/portfolio/crop-insurance-impact.html).

## Data

All public and downloaded by `tools/fetch_data.py`, with no account. Files stay outside the repository.

| Source | What it is used for | Licence |
|---|---|---|
| MAPA, [SISSER, Dados do PSR](https://dados.agricultura.gov.br/dataset/sisser3) | Subsidised policies 2006-2025: municipality, crop, area, premium, subsidy, indemnity and its cause, aggregated while streaming | CC BY |
| IBGE, Produção Agrícola Municipal (SIDRA table 1612) | Area planted and harvested, output, yield and value of soybeans, corn and wheat by municipality, 2000-2024 | "Fonte: IBGE" |
| IBGE, municipal mesh (API de malhas) | Municipal centroids | "Fonte: IBGE" |
| University of East Anglia CRU, [CRU TS 4.09](https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.09/) precipitation | Monthly rain on a 0.5° grid, 1901-2024, for the SPI-6 | Open Government Licence v3.0 |

Not used, and why: the Banco Central SICOR rural credit service did not answer filtered queries and its bulk
files exceed what the case downloads; the state programmes that add to the federal subsidy were
intermittent and crop-specific, so a clean treatment date could not be set.

## Results (2,754 municipalities, 2000-2024)

* **Grain area.** TWFE says +53%; 22% of its weight comes from "forbidden" comparisons. Callaway and
  Sant'Anna (not-yet-treated) give +22%, but adopters were already growing faster (pre-trend test p < 0.001);
  net of each municipality's 2000-2005 trend the effect is zero (-0.4%, s.e. 8.8%), and the Rambachan-Roth
  interval for the first three years includes zero (-18% to +29%). The net effect depends on the adoption
  threshold (+7.7%, s.e. 6.9%, at 10%; +25%, s.e. 8.8%, at 1%): no robust evidence of added area.
* **Soybean yield.** 191 kg/ha lower after adoption (s.e. 52), about 7%; survives a linear continuation of
  the pre-trend (-491 to -72 kg/ha) but not larger violations, is not significant against never-treated
  controls alone, and holds at the 1% and 10% thresholds (-132 and -156 kg/ha).
* **Drought.** Where coverage was under 5%, a drought cuts next season's grain area by 3.7%; with 40% or more
  insured the cut disappears. Drought-year indemnities: R$ 202 per hectare planted in the most insured
  municipalities against R$ 2.70 in the least.
* **Tests.** 41 (39 in Python, with the page's JavaScript against Python; 2 in R, the group-time estimator
  against the `did` package).

## Run

```bash
pip install -e ".[dev,climate]"
python -I tools/fetch_data.py ~/data/crop-insurance all
python -m cix.cli all --data ~/data/crop-insurance
pytest -v
cd R/tests && Rscript -e 'testthat::test_dir(".")'
```

R 4.4 with `did`, `fixest`, `bacondecomp`, `HonestDiD`, `data.table`, `arrow` and `jsonlite`.

## References

- Cai, J. (2016). The Impact of Insurance Provision on Household Production and Financial Decisions. *American Economic Journal: Economic Policy*, 8(2), 44-88. [doi:10.1257/pol.20130371](https://doi.org/10.1257/pol.20130371)
- Callaway, B. and Sant’Anna, P. H. C. (2021). Difference-in-Differences with multiple time periods. *Journal of Econometrics*, 225(2), 200-230. [doi:10.1016/j.jeconom.2020.12.001](https://doi.org/10.1016/j.jeconom.2020.12.001)
- de Chaisemartin, C. and D’Haultfœuille, X. (2020). Two-Way Fixed Effects Estimators with Heterogeneous Treatment Effects. *American Economic Review*, 110(9), 2964-2996. [doi:10.1257/aer.20181169](https://doi.org/10.1257/aer.20181169)
- Goodman-Bacon, A. (2021). Difference-in-differences with variation in treatment timing. *Journal of Econometrics*, 225(2), 254-277. [doi:10.1016/j.jeconom.2021.03.014](https://doi.org/10.1016/j.jeconom.2021.03.014)
- Guttman, N. B. (1999). Accepting The Standardized Precipitation Index: A Calculation Algorithm. *JAWRA Journal of the American Water Resources Association*, 35(2), 311-322. [doi:10.1111/j.1752-1688.1999.tb03592.x](https://doi.org/10.1111/j.1752-1688.1999.tb03592.x)
- Harris, I., Osborn, T. J., Jones, P. and Lister, D. (2020). Version 4 of the CRU TS monthly high-resolution gridded multivariate climate dataset. *Scientific Data*, 7(1). [doi:10.1038/s41597-020-0453-3](https://doi.org/10.1038/s41597-020-0453-3)
- Karlan, D., Osei, R., Osei-Akoto, I. and Udry, C. (2014). Agricultural Decisions after Relaxing Credit and Risk Constraints. *The Quarterly Journal of Economics*, 129(2), 597-652. [doi:10.1093/qje/qju002](https://doi.org/10.1093/qje/qju002)
- McKenzie, D. (2012). Beyond baseline and follow-up: The case for more T in experiments. *Journal of Development Economics*, 99(2), 210-221. [doi:10.1016/j.jdeveco.2012.01.002](https://doi.org/10.1016/j.jdeveco.2012.01.002)
- Mobarak, A. M. and Rosenzweig, M. R. (2013). Informal Risk Sharing, Index Insurance, and Risk Taking in Developing Countries. *American Economic Review*, 103(3), 375-380. [doi:10.1257/aer.103.3.375](https://doi.org/10.1257/aer.103.3.375)
- Ozaki, V. A. (2008). Em busca de um novo paradigma para o seguro rural no Brasil. *Revista de Economia e Sociologia Rural*, 46(1), 97-119. [doi:10.1590/s0103-20032008000100005](https://doi.org/10.1590/s0103-20032008000100005)
- Rambachan, A. and Roth, J. (2023). A More Credible Approach to Parallel Trends. *Review of Economic Studies*, 90(5), 2555-2591. [doi:10.1093/restud/rdad018](https://doi.org/10.1093/restud/rdad018)
- Roth, J. (2022). Pretest with Caution: Event-Study Estimates after Testing for Parallel Trends. *American Economic Review: Insights*, 4(3), 305-322. [doi:10.1257/aeri.20210236](https://doi.org/10.1257/aeri.20210236)
- Sant’Anna, P. H. C. and Zhao, J. (2020). Doubly robust difference-in-differences estimators. *Journal of Econometrics*, 219(1), 101-122. [doi:10.1016/j.jeconom.2020.06.003](https://doi.org/10.1016/j.jeconom.2020.06.003)
- Smith, V. H. and Goodwin, B. K. (1996). Crop Insurance, Moral Hazard, and Agricultural Chemical Use. *American Journal of Agricultural Economics*, 78(2), 428-438. [doi:10.2307/1243714](https://doi.org/10.2307/1243714)
- Sun, L. and Abraham, S. (2021). Estimating dynamic treatment effects in event studies with heterogeneous treatment effects. *Journal of Econometrics*, 225(2), 175-199. [doi:10.1016/j.jeconom.2020.09.006](https://doi.org/10.1016/j.jeconom.2020.09.006)

## Licence

Code under the MIT licence. Data under the terms of each source above.
