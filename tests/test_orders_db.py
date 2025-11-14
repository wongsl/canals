import tempfile
import os
import orders_db


def test_init_and_insert_get_list_update():
    tf = tempfile.NamedTemporaryFile(delete=False)
    tf.close()
    db_path = tf.name
    try:
        # init
        orders_db.init_db(db_path)

        payload = {'user_id': 'u1', 'items': [{'sku': 'widget_001', 'quantity': 1}]}
        row_id = orders_db.insert_order(db_path, payload, 'wh_nyc', 1.23, 40.7, -73.9, transaction_id='tx1', amount=12.34)
        assert isinstance(row_id, int)

        got = orders_db.get_order(db_path, row_id)
        assert got is not None
        assert got['assigned_warehouse_id'] == 'wh_nyc'

        lst = orders_db.list_orders(db_path, limit=10)
        assert any(r['id'] == row_id for r in lst)

        updated = orders_db.update_order_payment(db_path, row_id, 'tx2', 20.0)
        assert updated is True
        got2 = orders_db.get_order(db_path, row_id)
        assert got2['payload']['user_id'] == 'u1'
    finally:
        os.unlink(db_path)
