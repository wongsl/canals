import localization


def test_geocode_mock_zip():
    coords = localization.geocode_mock({'zip': '10001'})
    assert coords is not None
    lat, lon = coords
    # Manhattan approx
    assert 40.7 < lat < 40.8
    assert -74.1 < lon < -73.9


def test_geocode_mock_address_fallback():
    coords = localization.geocode_mock({'address': '350 5th Ave, New York, NY'})
    assert coords is not None
    lat, lon = coords
    # Should map to NYC warehouse in fallback
    assert abs(lat - localization.WAREHOUSES[0]['lat']) < 0.5


def test_find_nearest_warehouses_sorted():
    # Use a point near Los Angeles and expect LA warehouse first
    lat, lon = 34.05, -118.24
    lst = localization.find_nearest_warehouses(lat, lon, count=3)
    assert len(lst) == 3
    first_wh, first_dist = lst[0]
    assert first_wh['id'] == 'wh_la'
    # distances should be non-decreasing
    dists = [d for (_, d) in lst]
    assert dists == sorted(dists)
