import pytest
from server.feeds34 import parse,classify


def test_rss():
    item = """<item><title>Monetary policy decisions</title>
    <link>https://www.ecb.europa.eu//press/test.html?id=1</link>
    <pubDate>Thu, 24 Dec 2026 08:00:00 +0100</pubDate></item>"""
    def feed(items):
        return ("<rss><channel><ttl>60</ttl>"+items+"</channel></rss>").encode()
    data,ttl = parse("ECB",feed(item*2+item.replace("eu/","eu.evil/")),1800000000000)
    assert len(data)==1 and data[0]["tag"]=="policy" and ttl==60
    assert data[0]["url"]=="https://www.ecb.europa.eu/press/test.html"
    with pytest.raises(ValueError):
        parse("ECB",feed(item),1000)
    with pytest.raises(ValueError):
        parse("Fed",feed(item),1800000000000)
    with pytest.raises(ValueError):
        parse("ECB",b"<!DOCTYPE rss>"+feed(item),1800000000000)
    assert classify("Mainnet upgrade")=="upgrade"
    assert classify("Security alert")=="security"
