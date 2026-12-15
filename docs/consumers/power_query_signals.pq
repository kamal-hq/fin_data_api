// Power Query M script for Power BI Desktop & Excel: Smart Money Convergence Signals
// Parameters required: BaseUrl (Text), Quarter (Text, e.g. "2025-Q3"), ApiKey (Text)

let
    Url = Text.TrimEnd(BaseUrl, "/") & "/v1/signals",
    RawJson = Web.Contents(
        Url,
        [
            Query = [
                quarter = Quarter,
                limit = "50",
                offset = "0",
                sort_by = "net_dollar_flow_usd_m",
                sort_dir = "desc"
            ],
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
            "signal_id", "quarter", "ticker", "issuer_name", "cusip",
            "signal_type", "funds_buying_count", "buyer_institutions",
            "cross_category", "net_dollar_flow_usd_m", "split_adjusted"
        }
    ),
    BuyersJoined = Table.TransformColumns(
        Expanded,
        {{"buyer_institutions", each Text.Combine(_, "; "), type text}}
    ),
    Typed = Table.TransformColumnTypes(
        BuyersJoined,
        {
            {"signal_id", type text},
            {"quarter", type text},
            {"ticker", type text},
            {"issuer_name", type text},
            {"cusip", type text},
            {"signal_type", type text},
            {"funds_buying_count", Int64.Type},
            {"cross_category", type logical},
            {"net_dollar_flow_usd_m", type number},
            {"split_adjusted", type logical}
        }
    )
in
    Typed
