-- Municipality x year panel, 2000-2024, for the three insured grains (soybeans, corn, wheat).
-- Inputs registered by cix/panel.py:
--   pam(ibge, year, crop, planted_ha, harvested_ha, output_t, yield_kg_ha, value_brl_k)
--   psr(ibge, year, crop, policies, area_ha, insured_value, premium, subsidy, indemnity, indemnity_drought, ...)
--   spi(ibge, month, spi)                         -- SPI-6 by month
-- Coverage is the area under subsidised policies of the policy year over the planted area of the year.
WITH grains AS (
    SELECT ibge, year,
           sum(planted_ha) AS planted_ha,
           sum(harvested_ha) AS harvested_ha,
           sum(output_t) AS output_t,
           sum(value_brl_k) AS value_brl_k,
           sum(CASE WHEN crop = 'soja' THEN planted_ha END) AS soy_ha,
           max(CASE WHEN crop = 'soja' THEN yield_kg_ha END) AS soy_yield,
           max(CASE WHEN crop = 'milho' THEN yield_kg_ha END) AS corn_yield
    FROM pam
    WHERE crop IN ('soja', 'milho', 'trigo')
    GROUP BY ibge, year
),
ins AS (
    SELECT ibge, year,
           sum(policies) AS policies,
           sum(area_ha) AS insured_ha,
           sum(subsidy) AS subsidy,
           sum(indemnity) AS indemnity,
           sum(indemnity_drought) AS indemnity_drought
    FROM psr
    WHERE crop IN ('soja', 'milho', 'trigo')
    GROUP BY ibge, year
),
dry AS (
    SELECT ibge, year(month) AS year, spi AS spi6_feb
    FROM spi
    WHERE month(month) = 2
)
SELECT g.ibge, g.year, g.planted_ha, g.harvested_ha, g.output_t, g.value_brl_k, g.soy_ha, g.soy_yield, g.corn_yield,
       coalesce(i.policies, 0) AS policies,
       coalesce(i.insured_ha, 0) AS insured_ha,
       coalesce(i.subsidy, 0) AS subsidy,
       coalesce(i.indemnity, 0) AS indemnity,
       coalesce(i.indemnity_drought, 0) AS indemnity_drought,
       CASE WHEN g.planted_ha > 0 THEN least(coalesce(i.insured_ha, 0) / g.planted_ha, 1.5) END AS coverage,
       d.spi6_feb
FROM grains g
LEFT JOIN ins i USING (ibge, year)
LEFT JOIN dry d USING (ibge, year)
ORDER BY g.ibge, g.year
