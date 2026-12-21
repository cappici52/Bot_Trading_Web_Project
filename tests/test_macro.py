from server.macro import meetings, releases


def test_official_meeting_dates_and_gaps():
    html = '2027 FOMC Meetings<div class="fomc-meeting__month"><strong>January</strong></div><div class="fomc-meeting__date">26-27</div>'
    assert meetings(html) == [('2027-01-26', '2027-01-27')]
    assert not meetings(html.replace('26-27', '26-29'))
    data = [{"year": "2026", "period": period, "value": value} for period, value in
            [("M01", "100"), ("M02", "105"), ("M03", "-"), ("M04", "500"), ("M13", "900")]]
    payload = {"status": "REQUEST_SUCCEEDED", "Results": [{"series": [
        {"seriesID": name, "data": data} for name in ["CES0000000001", "CUSR0000SA0", "LNS14000000"]]}]}
    result = releases(payload)
    assert result["NFP"] == result["CPI"] == [{"month": "2026-02", "value": 5}]
    assert len(result["Unemployment"]) == 3
    assert not releases({"status": "REQUEST_FAILED"})
