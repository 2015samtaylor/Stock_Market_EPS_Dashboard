"""Zacks.com scraping for EPS projections and consensus table."""

import pandas as pd
import requests
from bs4 import BeautifulSoup


def get_next_numbers(symbol: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    session = requests.Session()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 6.1) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/41.0.2228.0 Safari/537.36"
        ),
    }
    sym = symbol.upper()
    url = f"https://www.zacks.com/stock/quote/{sym}/detailed-earning-estimates"
    response = session.get(url, headers=headers, timeout=60)
    soup = BeautifulSoup(response.content, "html.parser")

    tags = soup.find_all(
        "a",
        href=f"/stock/chart/{sym}/price-consensus-eps-surprise-chart",
    )
    number_values = [tag.text for tag in tags]

    th_nodes = soup.find_all("th", {"class": ""})
    tag_list = [t.text for t in th_nodes]
    t = pd.DataFrame(tag_list, columns=["Tags"])
    t = pd.DataFrame(t["Tags"].drop_duplicates())
    t = t[t["Tags"].str.contains("Qtr|Year")]

    frame = {"Revenue": number_values[1:5], "EPS": number_values[6:10]}
    index = list(t["Tags"].iloc[0:4].values)
    scrape = pd.DataFrame(frame, index=index)

    tds = soup.find_all("td", {"class": "alpha"})
    data = []
    for td in tds:
        if td.text in (
            "Current",
            "7 Days Ago",
            "30 Days Ago",
            "60 Days Ago",
            "90 Days Ago",
        ):
            sib = td.find_next_siblings("td")
            data.append(
                {
                    "Period": td.text,
                    "Value1": sib[0].text,
                    "Value2": sib[1].text,
                    "Value3": sib[2].text,
                    "Value4": sib[3].text,
                }
            )

    consensus = pd.DataFrame(data)
    consensus = consensus.set_index("Period")
    col_dict = dict(zip(list(consensus.columns), index))
    consensus = consensus.rename(columns=col_dict)
    return scrape, consensus
