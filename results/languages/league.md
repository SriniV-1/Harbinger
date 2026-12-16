# Language league: forecasting the next security-fix sites, by language

Same model and walk-forward protocol for every language, trained and scored on that language's own projects. Recall = share of next-quarter fix sites inside the top-ranked functions. 'Rule' = fix history, then size (the strongest simple rule). Gain CI is a paired bootstrap over (project, quarter).

| language                |   projects |   quarters |   function-forecasts |   fix sites |   model top 1% |   rule top 1% |   gain top 1% | gain CI          |   model top 5% |   rule top 5% |   gain top 5% |   model 20% of lines |
|:------------------------|-----------:|-----------:|---------------------:|------------:|---------------:|--------------:|--------------:|:-----------------|---------------:|--------------:|--------------:|---------------------:|
| JavaScript / TypeScript |         20 |         15 |               991856 |         855 |          0.097 |         0.083 |         0.014 | [-0.012, +0.047] |          0.240 |         0.180 |         0.060 |                0.239 |
| Go                      |         23 |         15 |              3513253 |        1904 |          0.057 |         0.044 |         0.013 | [-0.004, +0.045] |          0.171 |         0.146 |         0.025 |                0.173 |
| Python                  |         24 |         15 |              1364017 |        1429 |          0.074 |         0.067 |         0.007 | [-0.014, +0.024] |          0.214 |         0.178 |         0.036 |                0.265 |
| C/C++                   |         63 |         15 |              4585465 |         995 |          0.136 |         0.130 |         0.006 | [-0.018, +0.029] |          0.329 |         0.280 |         0.048 |                0.287 |
| Java                    |         20 |         15 |              7039292 |         861 |          0.103 |         0.100 |         0.003 | [-0.037, +0.041] |          0.310 |         0.333 |        -0.023 |                0.322 |
| Rust                    |         19 |         15 |              1038445 |         682 |          0.048 |         0.067 |        -0.019 | [-0.048, +0.011] |          0.160 |         0.169 |        -0.009 |                0.163 |
