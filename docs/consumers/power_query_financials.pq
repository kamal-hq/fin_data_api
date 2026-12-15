// Power Query M script for Power BI Desktop & Excel (From Web -> Blank Query)
// IMPORTANT: Define three Power Query parameters first:
//   BaseUrl   (Text) e.g. "https://fin-data-api.onrender.com"
//   Ticker    (Text) e.g. "KO"
//   ApiKey    (Text) entered privately in your workbook parameter — NEVER commit secrets!

let
    Url = Text.TrimEnd(BaseUrl, "/") & "/v1/financials/" & Uri.EscapeDataString(Text.Upper(Ticker)),
    RawJson = Web.Contents(
        Url,
        [
            Query = [limit = "24", offset = "0"],
            Headers = [
                #"Accept" = "application/json",
                #"X-API-Key" = ApiKey
            ],
            Timeout = #duration(0, 0, 90, 0)
        ]
    ),
    Parsed = Json.Document(RawJson),
    Items = Parsed[items],
    AsTable = Table.FromList(Items, Splitter.SplitByNothing(), null, null, ExtraValues.Error),
    Expanded = Table.ExpandRecordColumn(
        AsTable,
        "Column1",
        {
            "ticker", "company_name", "period_key", "fiscal_year", "fiscal_quarter",
            "period_end_date", "revenue_usd", "gross_profit_usd", "operating_income_usd",
            "net_income_usd", "free_cash_flow_usd", "gross_margin_pct",
            "operating_margin_pct", "net_margin_pct", "current_ratio",
            "liabilities_to_equity", "revenue_yoy_pct", "ttm_revenue_usd",
            "ttm_net_margin_pct", "ttm_roa_pct", "ttm_roe_pct"
        }
    ),
    Typed = Table.TransformColumnTypes(
        Expanded,
        {
            {"ticker", type text},
            {"company_name", type text},
            {"period_key", type text},
            {"fiscal_year", Int64.Type},
            {"fiscal_quarter", Int64.Type},
            {"period_end_date", type date},
            {"revenue_usd", type number},
            {"gross_profit_usd", type number},
            {"operating_income_usd", type number},
            {"net_income_usd", type number},
            {"free_cash_flow_usd", type number},
            {"gross_margin_pct", type number},
            {"operating_margin_pct", type number},
            {"net_margin_pct", type number},
            {"current_ratio", type number},
            {"liabilities_to_equity", type number},
            {"revenue_yoy_pct", type number},
            {"ttm_revenue_usd", type number},
            {"ttm_net_margin_pct", type number},
            {"ttm_roa_pct", type number},
            {"ttm_roe_pct", type number}
        }
    )
in
    Typed
