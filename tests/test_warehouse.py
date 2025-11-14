import warehouse


def test_get_stock_and_availability():
    # Known warehouse and sku
    qty = warehouse.get_stock('wh_nyc', 'widget_001')
    assert isinstance(qty, int)
    # Check availability for small quantity
    items = [{'sku': 'widget_001', 'quantity': 1}]
    res = warehouse.check_availability('wh_nyc', items)
    assert res['all_available'] is True


def test_reserve_items_and_decrement():
    wh = 'wh_chi'
    sku = 'gadget_123'
    before = warehouse.get_stock(wh, sku)
    items = [{'sku': sku, 'quantity': 2}]
    resp = warehouse.reserve_items(wh, items)
    assert resp['success'] is True
    after = warehouse.get_stock(wh, sku)
    assert after == before - 2


def test_reserve_insufficient():
    wh = 'wh_mia'
    sku = 'thingamajig_789'
    # request more than available
    available = warehouse.get_stock(wh, sku)
    resp = warehouse.reserve_items(wh, [{'sku': sku, 'quantity': available + 1000}])
    assert resp['success'] is False
