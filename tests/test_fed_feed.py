import pytest

from server.fed_feed import parse_feed


def test_feed_accepts_only_dated_official_headlines():
    url = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20200101a.htm"
    item = f"<item><title>Policy</title><link>{url}</link><pubDate>Wed, 1 Jan 2020 19:00:00 GMT</pubDate></item>"
    feed = ("<rss><channel>" + item + item.replace("www.", "other.") +
            item.replace("2020 19:", "2090 19:") + "</channel></rss>").encode()
    assert parse_feed(feed, 1700000000) == [{"title": "Policy", "url": url, "published": 1577905200000}]
    with pytest.raises(ValueError):
        parse_feed(b"<!DOCTYPE rss><rss/>", 1700000000)
