# Transcript of Figure 2: Coordinate Description of Three-Year Price Forecast

Based on the "Three-Year Price Forecast Curve" in the problem, the horizontal axis time points and the vertical axis pig prices (RMB/kg) can be mapped into the following table.

## Pig Price Forecast Coordinate Data Table

| No. | Horizontal axis (Forecast year.month.day) | Estimated vertical axis (Pig price: RMB/kg) |
|-----|--------------------------------------------|---------------------------------------------|
| 1   | D2.6.12                                    | 19.3                                        |
| 2   | D2.8.2                                     | 18.9                                        |
| 3   | D2.9.22                                    | 19.4                                        |
| 4   | D2.11.12                                   | 16.9                                        |
| 5   | D3.1.2                                     | 17.6                                        |
| 6   | D3.2.22                                    | 15.7                                        |
| 7   | D3.4.12                                    | 14.1                                        |
| 8   | D3.6.2                                     | 13.6                                        |
| 9   | D3.7.22                                    | 13.7                                        |
| 10  | D3.9.12                                    | 14.8                                        |
| 11  | D3.11.2                                    | 14.4                                        |
| 12  | D3.12.22                                   | 17.5                                        |
| 13  | D4.2.12                                    | 14.1                                        |
| 14  | D4.4.2                                     | 12.3                                        |
| 15  | D4.5.22                                    | 14.2                                        |
| 16  | D4.7.12                                    | 15.7                                        |
| 17  | D4.9.2                                     | 15.8                                        |
| 18  | D4.10.22                                   | 15.8                                        |
| 19  | D4.12.12                                   | 13.1                                        |
| 20  | D5.2.2                                     | 12.1                                        |
| 21  | D5.3.22                                    | 10.8                                        |
| 22  | D5.5.12                                    | 13.5                                        |

## Coordinate Notes

- The format of the horizontal axis is `D[year].[month].[day]`. According to the problem description, `D2` indicates the second year after the start of the forecast, `D3` indicates the third year, and so on.
- The time interval between adjacent tick marks is relatively regular, approximately 50 days.
- The unit of the vertical axis is "RMB/kg".
- If the subsequent model requires discrete time price inputs, this table can be used directly; if a continuous price function is needed, interpolation or piecewise fitting can be performed based on these coordinate points.