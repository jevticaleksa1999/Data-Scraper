import pandas as pd


def summarize(records, mode):
    frame = pd.DataFrame(records)
    summary = {"records": len(frame)}
    if not len(frame):
        return summary
    if mode == "products":
        summary["with_price"] = int(frame["price"].ne("").sum())
        summary["missing_price"] = int(frame["price"].eq("").sum())
    elif mode == "transactions":
        summary["top_senders"] = {
            str(key): int(value) for key, value in frame["from_address"].value_counts().head(5).items()
        }
    elif mode == "links":
        summary["unique_urls"] = int(frame["url"].nunique())
    return summary
